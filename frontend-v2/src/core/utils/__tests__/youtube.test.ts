import { describe, it, expect } from 'vitest';
import {
  parseYouTubeUrl,
  getYouTubeThumbnail,
  isValidYouTubeUrl,
  parseYouTubeUrlComplete,
  extractStartTime,
  getYouTubeVideoUrl,
  isValidVideoId
} from '@core/utils/youtube';

describe('youtube utils', () => {
  describe('parseYouTubeUrl', () => {
    it('should parse standard YouTube URLs', () => {
      expect(parseYouTubeUrl('https://www.youtube.com/watch?v=dQw4w9WgXcQ')).toBe('dQw4w9WgXcQ');
      expect(parseYouTubeUrl('https://youtube.com/watch?v=dQw4w9WgXcQ')).toBe('dQw4w9WgXcQ');
    });

    it('should parse shortened youtu.be URLs', () => {
      expect(parseYouTubeUrl('https://youtu.be/dQw4w9WgXcQ')).toBe('dQw4w9WgXcQ');
      expect(parseYouTubeUrl('https://www.youtu.be/dQw4w9WgXcQ')).toBe('dQw4w9WgXcQ');
    });

    it('should parse YouTube Shorts URLs', () => {
      expect(parseYouTubeUrl('https://youtube.com/shorts/dQw4w9WgXcQ')).toBe('dQw4w9WgXcQ');
      expect(parseYouTubeUrl('https://www.youtube.com/shorts/dQw4w9WgXcQ')).toBe('dQw4w9WgXcQ');
    });

    it('should handle URLs with additional parameters', () => {
      expect(parseYouTubeUrl('https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=120s')).toBe('dQw4w9WgXcQ');
      expect(parseYouTubeUrl('https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL123')).toBe('dQw4w9WgXcQ');
    });

    it('should return null for invalid URLs', () => {
      expect(parseYouTubeUrl('https://example.com')).toBeNull();
      expect(parseYouTubeUrl('not-a-url')).toBeNull();
      expect(parseYouTubeUrl('')).toBeNull();
    });
  });

  describe('getYouTubeThumbnail', () => {
    it('should generate correct thumbnail URLs', () => {
      const videoId = 'dQw4w9WgXcQ';
      
      expect(getYouTubeThumbnail(videoId, 'default')).toBe(
        `https://img.youtube.com/vi/${videoId}/default.jpg`
      );
      
      expect(getYouTubeThumbnail(videoId, 'medium')).toBe(
        `https://img.youtube.com/vi/${videoId}/mqdefault.jpg`
      );
      
      expect(getYouTubeThumbnail(videoId, 'high')).toBe(
        `https://img.youtube.com/vi/${videoId}/hqdefault.jpg`
      );
      
      expect(getYouTubeThumbnail(videoId, 'max')).toBe(
        `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`
      );
    });

    it('should default to medium quality', () => {
      const videoId = 'dQw4w9WgXcQ';
      expect(getYouTubeThumbnail(videoId)).toBe(
        `https://img.youtube.com/vi/${videoId}/mqdefault.jpg`
      );
    });

    it('should handle empty videoId', () => {
      expect(getYouTubeThumbnail('')).toBe('');
    });
  });

  describe('isValidYouTubeUrl', () => {
    it('should validate correct YouTube URLs', () => {
      expect(isValidYouTubeUrl('https://www.youtube.com/watch?v=dQw4w9WgXcQ')).toBe(true);
      expect(isValidYouTubeUrl('https://youtu.be/dQw4w9WgXcQ')).toBe(true);
      expect(isValidYouTubeUrl('https://youtube.com/shorts/dQw4w9WgXcQ')).toBe(true);
    });

    it('should reject invalid URLs', () => {
      expect(isValidYouTubeUrl('https://example.com')).toBe(false);
      expect(isValidYouTubeUrl('not-a-url')).toBe(false);
      expect(isValidYouTubeUrl('')).toBe(false);
    });
  });

  describe('extractStartTime', () => {
    it('should extract time in seconds from t parameter', () => {
      expect(extractStartTime('https://youtube.com/watch?v=dQw4w9WgXcQ&t=120')).toBe(120);
      expect(extractStartTime('https://youtube.com/watch?v=dQw4w9WgXcQ&t=1m30s')).toBe(90);
      expect(extractStartTime('https://youtube.com/watch?v=dQw4w9WgXcQ&t=1h2m3s')).toBe(3723);
    });

    it('should extract time from start parameter', () => {
      expect(extractStartTime('https://youtube.com/watch?v=dQw4w9WgXcQ&start=300')).toBe(300);
    });

    it('should return undefined for URLs without time', () => {
      expect(extractStartTime('https://youtube.com/watch?v=dQw4w9WgXcQ')).toBeUndefined();
      expect(extractStartTime('')).toBeUndefined();
    });
  });

  describe('parseYouTubeUrlComplete', () => {
    it('should parse complete URL information', () => {
      const result = parseYouTubeUrlComplete('https://youtube.com/watch?v=dQw4w9WgXcQ&t=120');
      expect(result.videoId).toBe('dQw4w9WgXcQ');
      expect(result.startTime).toBe(120);
      expect(result.isValid).toBe(true);
    });

    it('should return invalid result for bad URLs', () => {
      const result = parseYouTubeUrlComplete('https://example.com');
      expect(result.videoId).toBe('');
      expect(result.startTime).toBeUndefined();
      expect(result.isValid).toBe(false);
    });
  });

  describe('getYouTubeVideoUrl', () => {
    it('should generate correct watch URLs', () => {
      expect(getYouTubeVideoUrl('dQw4w9WgXcQ')).toBe('https://youtube.com/watch?v=dQw4w9WgXcQ');
    });

    it('should return empty string for invalid IDs', () => {
      expect(getYouTubeVideoUrl('')).toBe('');
      expect(getYouTubeVideoUrl('invalid')).toBe('');
    });
  });

  describe('isValidVideoId', () => {
    it('should validate correct video IDs', () => {
      expect(isValidVideoId('dQw4w9WgXcQ')).toBe(true);
      expect(isValidVideoId('ABC123_-xyz')).toBe(true);
    });

    it('should reject invalid video IDs', () => {
      expect(isValidVideoId('')).toBe(false);
      expect(isValidVideoId('short')).toBe(false);
      expect(isValidVideoId('waytoolongforayoutubevideoid')).toBe(false);
      expect(isValidVideoId('invalid@chars')).toBe(false);
    });
  });
});
