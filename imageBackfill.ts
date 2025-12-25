/**
 * IMOVA.AI - Manual Image Backfill API
 * Manually fix properties without images on demand
 */

import { Router } from 'express';
import { storage } from '../storage';
import axios from 'axios';
import * as cheerio from 'cheerio';

const router = Router();

interface BackfillResult {
  total: number;
  processed: number;
  successful: number;
  errors: number;
  results: Array<{
    id: number;
    reference: string;
    status: 'success' | 'error';
    imagesFound: number;
    message: string;
  }>;
}

async function extractImagesFromUrl(url: string): Promise<string[]> {
  try {
    const response = await axios.get(url, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
      },
      timeout: 10000
    });

    const $ = cheerio.load(response.data);
    const imageUrls: string[] = [];

    // 🚀 ROBUST Gallery Images - Multiple selectors + lazy-loading support
    const gallerySelectors = [
      'alpha-details-gallery',
      'gallery', 
      'owl-carousel',
      'property-details-gallery',
      'property-gallery',
      'photos'
    ];

    let galleryFound = false;
    for (const selector of gallerySelectors) {
      const gallery = $(`.${selector}`);
      if (gallery.length > 0) {
        console.log(`✅ Found gallery with selector: ${selector}`);
        galleryFound = true;

        // Extract from <img> tags
        gallery.find('img').each((_, img) => {
          const $img = $(img);
          const src = $img.attr('src') || $img.attr('data-src') || $img.attr('data-lazy') || $img.attr('data-original');
          
          if (src) {
            const fullUrl = src.startsWith('http') ? src : new URL(src, url).href;
            imageUrls.push(fullUrl);
          }
        });

        // Extract from <a> tags (lightbox galleries)
        gallery.find('a[href]').each((_, link) => {
          const href = $(link).attr('href');
          if (href && /\.(jpg|jpeg|png|webp|gif)$/i.test(href)) {
            const fullUrl = href.startsWith('http') ? href : new URL(href, url).href;
            imageUrls.push(fullUrl);
          }
        });

        break;
      }
    }

    // Fallback: og:image if no gallery found
    if (!galleryFound || imageUrls.length === 0) {
      const ogImage = $('meta[property="og:image"]').attr('content');
      if (ogImage) {
        imageUrls.push(ogImage);
      }
    }

    // Remove duplicates and limit to 20
    const uniqueImages = Array.from(new Set(imageUrls));
    return uniqueImages.slice(0, 20);

  } catch (error) {
    console.error(`❌ Error extracting images from ${url}:`, error);
    return [];
  }
}

// Manual backfill endpoint
router.post('/manual', async (req, res) => {
  try {
    console.log('🚀 Starting manual image backfill...');
    
    // Get properties without images
    const allProperties = await storage.getProperties(22);
    const propertiesWithoutImages = allProperties.filter(prop => !prop.images || prop.images.length === 0);
    
    console.log(`📊 Found ${propertiesWithoutImages.length} properties without images`);

    const result: BackfillResult = {
      total: propertiesWithoutImages.length,
      processed: 0,
      successful: 0,
      errors: 0,
      results: []
    };

    if (propertiesWithoutImages.length === 0) {
      return res.json({
        ...result,
        message: 'All properties already have images!'
      });
    }

    // Process first 25 properties to avoid timeout
    const batch = propertiesWithoutImages.slice(0, 25);
    
    for (const property of batch) {
      const url = property.externalUrl || property.sourceUrl;
      result.processed++;
      
      if (!url) {
        result.errors++;
        result.results.push({
          id: property.id,
          reference: property.reference,
          status: 'error',
          imagesFound: 0,
          message: 'No URL available'
        });
        continue;
      }

      try {
        console.log(`🔄 Processing ${property.reference}...`);
        const images = await extractImagesFromUrl(url);
        
        if (images.length > 0) {
          // Update property with images
          await storage.updateProperty(property.id, { images });
          result.successful++;
          result.results.push({
            id: property.id,
            reference: property.reference,
            status: 'success',
            imagesFound: images.length,
            message: `Added ${images.length} images`
          });
          console.log(`✅ ${property.reference}: Added ${images.length} images`);
        } else {
          result.errors++;
          result.results.push({
            id: property.id,
            reference: property.reference,
            status: 'error',
            imagesFound: 0,
            message: 'No images found'
          });
          console.log(`⚠️  ${property.reference}: No images found`);
        }
        
        // Small delay to avoid overwhelming the server
        await new Promise(resolve => setTimeout(resolve, 500));
        
      } catch (error) {
        result.errors++;
        result.results.push({
          id: property.id,
          reference: property.reference,
          status: 'error',
          imagesFound: 0,
          message: `Error: ${error}`
        });
        console.error(`❌ ${property.reference}: Error -`, error);
      }
    }

    console.log(`🎯 Backfill completed: ${result.successful} successful, ${result.errors} errors`);
    
    res.json({
      ...result,
      message: `Processed ${result.processed} properties. ${result.successful} successful, ${result.errors} errors.`,
      remainingWithoutImages: propertiesWithoutImages.length - result.processed
    });

  } catch (error) {
    console.error('❌ Manual backfill error:', error);
    res.status(500).json({ 
      error: 'Failed to run image backfill',
      message: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});

// Get status of properties without images
router.get('/status', async (req, res) => {
  try {
    const allProperties = await storage.getProperties(22);
    const propertiesWithoutImages = allProperties.filter(prop => !prop.images || prop.images.length === 0);
    
    res.json({
      total: allProperties.length,
      withoutImages: propertiesWithoutImages.length,
      withImages: allProperties.length - propertiesWithoutImages.length,
      percentage: ((allProperties.length - propertiesWithoutImages.length) / allProperties.length * 100).toFixed(1)
    });
  } catch (error) {
    res.status(500).json({ error: 'Failed to get status' });
  }
});

export default router;