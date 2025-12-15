-- Initialization SQL for Methodical Library
-- This script runs when PostgreSQL container starts for the first time

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create custom types
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('admin', 'moderator', 'author', 'user');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE material_type AS ENUM ('video', 'document', 'presentation', 'audio', 'image');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE material_status AS ENUM ('draft', 'pending', 'published', 'rejected', 'archived');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE activity_action AS ENUM ('view', 'download', 'share', 'like', 'comment', 'rate');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Function for updating timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Function for updating material search vector
CREATE OR REPLACE FUNCTION materials_search_vector_update() RETURNS trigger AS $$
BEGIN
    NEW.search_vector :=
        setweight(to_tsvector('russian', coalesce(NEW.title_ru, '')), 'A') ||
        setweight(to_tsvector('russian', coalesce(NEW.description_ru, '')), 'B') ||
        setweight(to_tsvector('simple', coalesce(NEW.title_kk, '')), 'A') ||
        setweight(to_tsvector('simple', coalesce(NEW.description_kk, '')), 'B');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Function for updating tag usage count
CREATE OR REPLACE FUNCTION update_tag_usage_count() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE tags SET usage_count = usage_count + 1 WHERE id = NEW.tag_id;
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE tags SET usage_count = usage_count - 1 WHERE id = OLD.tag_id;
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Function for updating material rating
CREATE OR REPLACE FUNCTION update_material_rating() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'INSERT' OR TG_OP = 'UPDATE' THEN
        UPDATE materials
        SET rating_avg = (SELECT AVG(rating)::DECIMAL(3,2) FROM ratings WHERE material_id = NEW.material_id),
            rating_count = (SELECT COUNT(*) FROM ratings WHERE material_id = NEW.material_id)
        WHERE id = NEW.material_id;
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE materials
        SET rating_avg = COALESCE((SELECT AVG(rating)::DECIMAL(3,2) FROM ratings WHERE material_id = OLD.material_id), 0),
            rating_count = (SELECT COUNT(*) FROM ratings WHERE material_id = OLD.material_id)
        WHERE id = OLD.material_id;
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Grant permissions (for application user if different from admin)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO app_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO app_user;
