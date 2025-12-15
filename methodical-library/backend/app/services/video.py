"""
Video processing service using FFmpeg.
"""

import asyncio
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Tuple, List

from app.config import settings


class VideoService:
    """Service for video processing operations."""

    # Quality presets for video encoding
    QUALITY_PRESETS = {
        "360p": {"width": 640, "height": 360, "bitrate": "800k", "audio_bitrate": "96k"},
        "480p": {"width": 854, "height": 480, "bitrate": "1400k", "audio_bitrate": "128k"},
        "720p": {"width": 1280, "height": 720, "bitrate": "2800k", "audio_bitrate": "128k"},
        "1080p": {"width": 1920, "height": 1080, "bitrate": "5000k", "audio_bitrate": "192k"},
    }

    def __init__(self):
        self.ffmpeg_path = settings.ffmpeg_path
        self.ffprobe_path = self.ffmpeg_path.replace("ffmpeg", "ffprobe")

    async def get_video_info(self, file_path: str) -> dict:
        """
        Get video metadata using ffprobe.

        Returns:
            Dict with duration, width, height, codec, bitrate, etc.
        """
        cmd = [
            self.ffprobe_path,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            file_path,
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                raise Exception(f"ffprobe error: {stderr.decode()}")

            data = json.loads(stdout.decode())

            # Extract video stream info
            video_stream = None
            audio_stream = None
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video" and not video_stream:
                    video_stream = stream
                elif stream.get("codec_type") == "audio" and not audio_stream:
                    audio_stream = stream

            format_info = data.get("format", {})

            return {
                "duration": int(float(format_info.get("duration", 0))),
                "size": int(format_info.get("size", 0)),
                "bitrate": int(format_info.get("bit_rate", 0)),
                "format": format_info.get("format_name"),
                "width": video_stream.get("width") if video_stream else None,
                "height": video_stream.get("height") if video_stream else None,
                "video_codec": video_stream.get("codec_name") if video_stream else None,
                "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
                "fps": self._parse_fps(video_stream.get("r_frame_rate")) if video_stream else None,
            }
        except Exception as e:
            raise Exception(f"Failed to get video info: {e}")

    def _parse_fps(self, fps_string: Optional[str]) -> Optional[float]:
        """Parse FPS from ffprobe format (e.g., '30/1')."""
        if not fps_string:
            return None
        try:
            if "/" in fps_string:
                num, den = fps_string.split("/")
                return round(int(num) / int(den), 2)
            return float(fps_string)
        except (ValueError, ZeroDivisionError):
            return None

    async def generate_thumbnail(
        self,
        input_path: str,
        output_path: str,
        time_offset: int = 5,
        width: int = 640,
        height: int = 360,
    ) -> str:
        """
        Generate video thumbnail.

        Args:
            input_path: Source video path
            output_path: Output thumbnail path
            time_offset: Seconds from start to capture
            width: Thumbnail width
            height: Thumbnail height

        Returns:
            Output path
        """
        cmd = [
            self.ffmpeg_path,
            "-y",  # Overwrite output
            "-ss", str(time_offset),  # Seek to offset
            "-i", input_path,
            "-vframes", "1",  # Single frame
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
            "-q:v", "2",  # JPEG quality
            output_path,
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()

        if process.returncode != 0:
            raise Exception(f"Thumbnail generation failed: {stderr.decode()}")

        return output_path

    async def convert_to_mp4(
        self,
        input_path: str,
        output_path: str,
        quality: str = "720p",
    ) -> str:
        """
        Convert video to MP4 (H.264).

        Args:
            input_path: Source video path
            output_path: Output MP4 path
            quality: Quality preset name

        Returns:
            Output path
        """
        preset = self.QUALITY_PRESETS.get(quality, self.QUALITY_PRESETS["720p"])

        cmd = [
            self.ffmpeg_path,
            "-y",
            "-i", input_path,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-vf", f"scale={preset['width']}:{preset['height']}:force_original_aspect_ratio=decrease",
            "-b:v", preset["bitrate"],
            "-c:a", "aac",
            "-b:a", preset["audio_bitrate"],
            "-movflags", "+faststart",  # Web optimization
            output_path,
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()

        if process.returncode != 0:
            raise Exception(f"Video conversion failed: {stderr.decode()}")

        return output_path

    async def generate_hls(
        self,
        input_path: str,
        output_dir: str,
        qualities: Optional[List[str]] = None,
    ) -> Tuple[str, List[str]]:
        """
        Generate HLS (HTTP Live Streaming) segments.

        Args:
            input_path: Source video path
            output_dir: Output directory for HLS files
            qualities: List of quality presets to generate

        Returns:
            Tuple of (master_playlist_path, variant_playlist_paths)
        """
        if qualities is None:
            qualities = ["360p", "720p"]

        os.makedirs(output_dir, exist_ok=True)

        variant_playlists = []
        streams_info = []

        for quality in qualities:
            preset = self.QUALITY_PRESETS.get(quality)
            if not preset:
                continue

            variant_dir = os.path.join(output_dir, quality)
            os.makedirs(variant_dir, exist_ok=True)

            playlist_path = os.path.join(variant_dir, "playlist.m3u8")

            cmd = [
                self.ffmpeg_path,
                "-y",
                "-i", input_path,
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-vf", f"scale={preset['width']}:{preset['height']}:force_original_aspect_ratio=decrease",
                "-b:v", preset["bitrate"],
                "-c:a", "aac",
                "-b:a", preset["audio_bitrate"],
                "-hls_time", "6",  # Segment duration
                "-hls_list_size", "0",  # Keep all segments
                "-hls_segment_filename", os.path.join(variant_dir, "segment_%03d.ts"),
                "-f", "hls",
                playlist_path,
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await process.communicate()

            if process.returncode != 0:
                raise Exception(f"HLS generation failed for {quality}: {stderr.decode()}")

            variant_playlists.append(playlist_path)
            bandwidth = int(preset["bitrate"].replace("k", "")) * 1000
            streams_info.append({
                "quality": quality,
                "bandwidth": bandwidth,
                "resolution": f"{preset['width']}x{preset['height']}",
                "path": f"{quality}/playlist.m3u8",
            })

        # Generate master playlist
        master_path = os.path.join(output_dir, "master.m3u8")
        master_content = "#EXTM3U\n#EXT-X-VERSION:3\n"

        for stream in sorted(streams_info, key=lambda x: x["bandwidth"]):
            master_content += f'#EXT-X-STREAM-INF:BANDWIDTH={stream["bandwidth"]},RESOLUTION={stream["resolution"]}\n'
            master_content += f'{stream["path"]}\n'

        with open(master_path, "w") as f:
            f.write(master_content)

        return master_path, variant_playlists

    async def extract_audio(
        self,
        input_path: str,
        output_path: str,
        format: str = "mp3",
    ) -> str:
        """Extract audio from video."""
        codec = "libmp3lame" if format == "mp3" else "aac"

        cmd = [
            self.ffmpeg_path,
            "-y",
            "-i", input_path,
            "-vn",  # No video
            "-c:a", codec,
            "-b:a", "192k",
            output_path,
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()

        if process.returncode != 0:
            raise Exception(f"Audio extraction failed: {stderr.decode()}")

        return output_path

    async def generate_preview_gif(
        self,
        input_path: str,
        output_path: str,
        start_time: int = 0,
        duration: int = 5,
        width: int = 320,
        fps: int = 10,
    ) -> str:
        """Generate animated GIF preview."""
        cmd = [
            self.ffmpeg_path,
            "-y",
            "-ss", str(start_time),
            "-t", str(duration),
            "-i", input_path,
            "-vf", f"fps={fps},scale={width}:-1:flags=lanczos",
            "-loop", "0",
            output_path,
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()

        if process.returncode != 0:
            raise Exception(f"GIF generation failed: {stderr.decode()}")

        return output_path
