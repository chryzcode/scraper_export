import { z } from "zod";

// Property Schema für das Dashboard - basierend auf Marshall's Spain Scraper
export const propertySchema = z.object({
  url: z.string(),
  price: z.string(),
  reference: z.string(),
  country: z.string(),
  province: z.string(),
  town: z.string(),
  type: z.string(),
  property_view: z.string().optional(),
  pool: z.string().optional(),
  parking: z.string().optional(),
  build_area: z.string().optional(),
  plot_area: z.string().optional(),
  bedrooms: z.string().optional(),
  bathrooms: z.string().optional(),
  fees_ibi: z.string().optional(),
  image_urls: z.array(z.string()),
  features: z.array(z.string()).optional(),
  amenities: z.array(z.string()).optional(),
  situation: z.string().optional(),
  description: z.string().optional(),
});

export const scraperStatusSchema = z.object({
  isRunning: z.boolean(),
  progress: z.object({
    currentPage: z.number(),
    totalPages: z.number(),
    propertiesFound: z.number(),
    propertiesOnCurrentPage: z.number(),
  }).optional(),
  message: z.string().optional(),
});

export type Property = z.infer<typeof propertySchema>;
export type ScraperStatus = z.infer<typeof scraperStatusSchema>;

export const propertyFiltersSchema = z.object({
  search: z.string().optional(),
  type: z.string().optional(),
  province: z.string().optional(),
  priceMin: z.number().optional(),
  priceMax: z.number().optional(),
  bedrooms: z.number().optional(),
  hasPool: z.boolean().optional(),
  hasParking: z.boolean().optional(),
  hasGarden: z.boolean().optional(),
});

export type PropertyFilters = z.infer<typeof propertyFiltersSchema>;