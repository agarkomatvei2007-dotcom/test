'use client';

import * as React from 'react';
import videojs from 'video.js';
import 'video.js/dist/video-js.css';

interface VideoPlayerProps {
  src: string;
  poster?: string;
  title?: string;
  autoplay?: boolean;
  onReady?: (player: any) => void;
  onTimeUpdate?: (currentTime: number) => void;
  onEnded?: () => void;
}

export function VideoPlayer({
  src,
  poster,
  title,
  autoplay = false,
  onReady,
  onTimeUpdate,
  onEnded,
}: VideoPlayerProps) {
  const videoRef = React.useRef<HTMLDivElement>(null);
  const playerRef = React.useRef<any>(null);

  React.useEffect(() => {
    // Make sure Video.js player is only initialized once
    if (!playerRef.current) {
      const videoElement = document.createElement('video-js');
      videoElement.classList.add('vjs-big-play-centered');
      videoRef.current?.appendChild(videoElement);

      const player = (playerRef.current = videojs(videoElement, {
        autoplay,
        controls: true,
        responsive: true,
        fluid: true,
        playbackRates: [0.5, 0.75, 1, 1.25, 1.5, 2],
        poster,
        sources: [
          {
            src,
            type: src.includes('.m3u8') ? 'application/x-mpegURL' : 'video/mp4',
          },
        ],
        controlBar: {
          children: [
            'playToggle',
            'volumePanel',
            'currentTimeDisplay',
            'timeDivider',
            'durationDisplay',
            'progressControl',
            'playbackRateMenuButton',
            'qualitySelector',
            'pictureInPictureToggle',
            'fullscreenToggle',
          ],
        },
        html5: {
          vhs: {
            overrideNative: true,
            enableLowInitialPlaylist: true,
            smoothQualityChange: true,
            handlePartialData: true,
          },
          nativeAudioTracks: false,
          nativeVideoTracks: false,
        },
      }));

      // Add title overlay
      if (title) {
        const titleDiv = document.createElement('div');
        titleDiv.className = 'vjs-title-bar';
        titleDiv.innerHTML = `<div class="vjs-title-bar-title">${title}</div>`;
        player.el().appendChild(titleDiv);
      }

      // Event handlers
      player.on('ready', () => {
        onReady?.(player);
      });

      player.on('timeupdate', () => {
        onTimeUpdate?.(player.currentTime());
      });

      player.on('ended', () => {
        onEnded?.();
      });

      // Save watch progress to localStorage
      const videoId = src.split('/').pop()?.split('.')[0];
      if (videoId) {
        const savedTime = localStorage.getItem(`video-progress-${videoId}`);
        if (savedTime) {
          player.currentTime(parseFloat(savedTime));
        }

        player.on('timeupdate', () => {
          localStorage.setItem(`video-progress-${videoId}`, player.currentTime().toString());
        });
      }
    } else {
      // Update source if it changes
      const player = playerRef.current;
      player.src({
        src,
        type: src.includes('.m3u8') ? 'application/x-mpegURL' : 'video/mp4',
      });
      if (poster) {
        player.poster(poster);
      }
    }
  }, [src, poster, title, autoplay, onReady, onTimeUpdate, onEnded]);

  // Dispose the Video.js player when the functional component unmounts
  React.useEffect(() => {
    const player = playerRef.current;

    return () => {
      if (player && !player.isDisposed()) {
        player.dispose();
        playerRef.current = null;
      }
    };
  }, []);

  return (
    <div data-vjs-player className="rounded-lg overflow-hidden">
      <div ref={videoRef} />
      <style jsx global>{`
        .vjs-title-bar {
          position: absolute;
          top: 0;
          left: 0;
          right: 0;
          padding: 1rem;
          background: linear-gradient(to bottom, rgba(0, 0, 0, 0.7), transparent);
          z-index: 1;
          pointer-events: none;
          opacity: 0;
          transition: opacity 0.3s;
        }

        .video-js:hover .vjs-title-bar,
        .video-js.vjs-paused .vjs-title-bar {
          opacity: 1;
        }

        .vjs-title-bar-title {
          color: white;
          font-size: 1rem;
          font-weight: 500;
          text-shadow: 0 1px 2px rgba(0, 0, 0, 0.5);
        }

        .video-js .vjs-control-bar {
          background: linear-gradient(to top, rgba(0, 0, 0, 0.8), transparent);
          padding-top: 2rem;
        }

        .video-js .vjs-big-play-button {
          background-color: hsl(var(--primary) / 0.9);
          border: none;
          border-radius: 50%;
          width: 80px;
          height: 80px;
          line-height: 80px;
          font-size: 3rem;
          left: 50%;
          top: 50%;
          transform: translate(-50%, -50%);
          transition: background-color 0.2s, transform 0.2s;
        }

        .video-js .vjs-big-play-button:hover {
          background-color: hsl(var(--primary));
          transform: translate(-50%, -50%) scale(1.1);
        }

        .video-js .vjs-play-progress,
        .video-js .vjs-volume-level {
          background-color: hsl(var(--primary));
        }

        .video-js .vjs-slider {
          background-color: rgba(255, 255, 255, 0.3);
        }

        .video-js .vjs-load-progress {
          background-color: rgba(255, 255, 255, 0.2);
        }

        .video-js .vjs-time-control {
          padding-left: 0.5rem;
          padding-right: 0.5rem;
        }

        .video-js .vjs-menu-button-popup .vjs-menu {
          background-color: rgba(0, 0, 0, 0.9);
          border-radius: 4px;
        }

        .video-js .vjs-menu li.vjs-selected {
          background-color: hsl(var(--primary));
        }

        .video-js .vjs-menu li:hover {
          background-color: hsl(var(--primary) / 0.5);
        }

        /* Picture-in-Picture button */
        .video-js .vjs-picture-in-picture-control {
          cursor: pointer;
        }

        /* Keyboard focus styles */
        .video-js .vjs-control:focus {
          text-shadow: 0 0 1em hsl(var(--primary));
        }

        /* Captions/subtitles styling */
        .video-js .vjs-text-track-display {
          font-size: 1.2rem;
        }

        /* Quality selector styling */
        .video-js .vjs-quality-selector {
          font-family: inherit;
        }
      `}</style>
    </div>
  );
}
