import { spawn } from 'child_process';
import fs from 'fs/promises';
import path from 'path';
import { db } from '../db';
import { sql } from 'drizzle-orm';
import { properties } from '../../shared/schema';
import { eq, and } from 'drizzle-orm';

interface ScraperProgress {
  status: 'running' | 'completed' | 'error' | 'idle';
  progress: number;
  message: string;
  propertiesProcessed: number;
  propertiesImported: number;
  errors: string[];
  startTime?: Date;
  endTime?: Date;
  batchesProcessed: number;
  incremental: boolean;
}

interface PropertyData {
  url: string;
  price?: string;
  reference?: string;
  country?: string;
  province?: string;
  town?: string;
  type?: string;
  property_view?: string;
  situation?: string;
  pool?: string;
  parking?: string;
  build_area?: string;
  plot_area?: string;
  bedrooms?: string;
  bathrooms?: string;
  fees_ibi?: string;
  description?: string;
  image_urls: string[];
  features: string[];
  amenities: string[];
}

export class PythonScraperService {
  private static instance: PythonScraperService;
  private currentProgress: ScraperProgress = {
    status: 'idle',
    progress: 0,
    message: 'Ready to start scraping',
    propertiesProcessed: 0,
    propertiesImported: 0,
    errors: [],
    batchesProcessed: 0,
    incremental: false
  };
  
  private runningProcess?: any;
  // 🔧 RELIABILITY FIX: Persistent buffer for robust stdout parsing
  private stdoutBuffer: string = '';

  static getInstance(): PythonScraperService {
    if (!PythonScraperService.instance) {
      PythonScraperService.instance = new PythonScraperService();
    }
    return PythonScraperService.instance;
  }

  getProgress(): ScraperProgress {
    return this.currentProgress;
  }

  async runScraper(tenantId: number = 22, useIncremental: boolean = false): Promise<void> {
    if (this.currentProgress.status === 'running') {
      throw new Error('Scraper is already running');
    }

    this.currentProgress = {
      status: 'running',
      progress: 0,
      message: 'Starting Python scraper...',
      propertiesProcessed: 0,
      propertiesImported: 0,
      errors: [],
      batchesProcessed: 0,
      incremental: useIncremental,
      startTime: new Date()
    };

    try {
      if (useIncremental) {
        // Run incremental scraper with batch processing
        await this.executeIncrementalPythonScraper(tenantId);
      } else {
        // Run traditional scraper
        await this.executePythonScraper(tenantId);
        await this.importJsonToDatabase(tenantId);
      }
      
      this.currentProgress.status = 'completed';
      this.currentProgress.progress = 100;
      this.currentProgress.message = `Scraping completed. ${this.currentProgress.propertiesImported} properties imported${this.currentProgress.incremental ? ` in ${this.currentProgress.batchesProcessed} batches` : ''}.`;
      this.currentProgress.endTime = new Date();
      
    } catch (error: any) {
      this.currentProgress.status = 'error';
      this.currentProgress.message = `Error: ${error?.message || 'Unknown error'}`;
      this.currentProgress.errors.push(error?.message || 'Unknown error');
      this.currentProgress.endTime = new Date();
      throw error;
    }
  }

  private async executePythonScraper(tenantId: number): Promise<void> {
    return new Promise(async (resolve, reject) => {
      const scraperPath = path.join(process.cwd(), 'server', 'scrapers');
      const pythonScript = path.join(scraperPath, 'main.py');
      const stateFile = path.join(scraperPath, 'scraper_state.json');

      this.currentProgress.message = 'Executing Python scraper...';
      this.currentProgress.progress = 10;

      // 🎯 SMART RESUME: Calculate optimal start page (no more wasting time on page 1!)
      const startPage = await this.calculateSmartStartPage(tenantId, stateFile);

      // Call Python script with correct start page
      const pythonArgs = ['--start-page', startPage.toString()];
      const pythonProcess = spawn('python3', [pythonScript, ...pythonArgs], {
        cwd: scraperPath,
        stdio: ['pipe', 'pipe', 'pipe']
      });

      // 🔧 MEMORY FIX: Remove memory-leaking output accumulation
      this.stdoutBuffer = ''; // Reset buffer for this run

      pythonProcess.stdout.on('data', async (data: any) => {
        // 🔧 RELIABILITY FIX: Robust stdout parsing with persistent buffer
        this.stdoutBuffer += data.toString();
        
        // Process only complete lines ending in \n
        const lines = this.stdoutBuffer.split('\n');
        // Keep the last incomplete line in buffer
        this.stdoutBuffer = lines.pop() || '';
        
        for (const line of lines) {
          if (!line.trim()) continue; // Skip empty lines
          
          // 🚀 STREAMING: Handle PROPERTY: lines for immediate import
          if (line.startsWith('PROPERTY:')) {
            try {
              const jsonStr = line.substring(9).trim();
              const propertyData = JSON.parse(jsonStr);
              
              // 🔧 TENANT FIX: Use correct tenantId parameter
              const wasImported = await this.importPropertyToDatabase(propertyData, tenantId);
              if (wasImported) {
                this.currentProgress.propertiesImported++;
                console.log(`🏠 Streaming import: ${propertyData.reference} (${this.currentProgress.propertiesImported} total)`);
              }
              
            } catch (error) {
              console.error('Failed to parse/import PROPERTY JSON:', line.substring(0, 100) + '...', error);
              this.currentProgress.errors.push(`Stream import error: ${error}`);
            }
          }
          
          // Parse PROGRESS: JSON updates from Python
          else if (line.startsWith('PROGRESS:') || line.includes('PROGRESS: {')) {
            try {
              // Handle both "PROGRESS:" and "PROGRESS: {" formats
              let jsonStr = line;
              if (line.startsWith('PROGRESS:')) {
                jsonStr = line.substring(9).trim();
              } else if (line.includes('PROGRESS: {')) {
                jsonStr = line.substring(line.indexOf('PROGRESS: ') + 10).trim();
              }
              
              const progressData = JSON.parse(jsonStr);
              
              // Handle new format with currentPage/totalPages
              if (progressData.currentPage && progressData.totalPages) {
                this.currentProgress.progress = Math.min(95, Math.round((progressData.currentPage / progressData.totalPages) * 100));
                this.currentProgress.propertiesProcessed = progressData.processed || this.currentProgress.propertiesProcessed;
              }
              
              // Handle legacy format
              if (progressData.progress !== undefined) {
                this.currentProgress.progress = progressData.progress;
              }
              if (progressData.propertiesProcessed !== undefined) {
                this.currentProgress.propertiesProcessed = progressData.propertiesProcessed;
              }
              
              // Always update message
              this.currentProgress.message = progressData.message || this.currentProgress.message;
              
            } catch (error) {
              console.error('Failed to parse progress JSON:', line, error);
            }
          }
          
          // Legacy parsing for compatibility - FIXED SCOPE BUG
          if (line.includes('Currently on page')) {
            const pageMatch = line.match(/page:?\s*(\d+)/i);
            if (pageMatch) {
              const currentPage = parseInt(pageMatch[1]);
              this.currentProgress.progress = Math.min(90, 10 + (currentPage / 50) * 80);
              this.currentProgress.message = `Scraping page ${currentPage}...`;
            }
          }
        }
      });

      pythonProcess.stderr.on('data', (data: any) => {
        // 🔧 MEMORY FIX: Only log errors, don't accumulate indefinitely
        const errorMsg = data.toString();
        if (errorMsg.trim()) {
          console.error('Python stderr:', errorMsg.trim());
        }
      });

      pythonProcess.on('close', (code: any) => {
        if (code === 0) {
          this.currentProgress.progress = 90;
          this.currentProgress.message = 'Python scraping completed, importing to database...';
          resolve();
        } else {
          const error = new Error(`Python scraper failed with code ${code}`);
          reject(error);
        }
      });

      pythonProcess.on('error', (error: any) => {
        reject(new Error(`Failed to start Python scraper: ${error.message}`));
      });
    });
  }

  // Normalize reference for consistent comparison (same logic as Python)
  private normalizeReference(reference: string): string {
    if (!reference) return '';
    // Only keep alphanumeric characters and convert to uppercase  
    return reference.trim().toUpperCase().replace(/[^A-Z0-9]/g, '');
  }

  // 🎯 SMART RESUME: Calculate optimal start page based on existing property count
  private async calculateSmartStartPage(tenantId: number, stateFile: string): Promise<number> {
    try {
      // Get current property count for this tenant
      const existingCount = await db.select({ count: sql`count(*)` })
        .from(properties)
        .where(eq(properties.tenantId, tenantId));
      
      const currentPropertyCount = Number(existingCount[0]?.count || 0);
      const propertiesPerPage = 25; // Marshall Spain typical page size
      
      // 🚀 EFFICIENCY BOOST: Add extra safety margin for rapid processing
      const safetyMargin = 3; // Start 3 pages earlier to ensure we don't miss any
      
      if (currentPropertyCount > 30) { // Only use smart resume if we have substantial data
        // Calculate which page we should start from (conservative approach)
        const calculatedStartPage = Math.floor(currentPropertyCount / propertiesPerPage);
        let smartStartPage = Math.max(1, calculatedStartPage - 1); // Start 1 page earlier for safety
        
        console.log(`🎯 SMART RESUME: Found ${currentPropertyCount} existing properties.`);
        console.log(`🎯 CALCULATED: Should start at page ${smartStartPage} instead of page 1! (${currentPropertyCount}÷${propertiesPerPage}=${calculatedStartPage})`);
        
        // Optional: Check state file for additional resume info
        try {
          const stateData = await fs.readFile(stateFile, 'utf-8');
          const state = JSON.parse(stateData);
          if (state.lastProcessedPage && state.lastProcessedPage > smartStartPage) {
            const stateStartPage = state.lastProcessedPage + 1;
            console.log(`📝 STATE FILE OVERRIDE: Using state page ${stateStartPage} (was calculated ${smartStartPage})`);
            return stateStartPage;
          }
        } catch (stateError) {
          // State file doesn't exist - that's fine, use calculated smart resume
        }
        
        return smartStartPage;
      } else {
        console.log(`🆕 FRESH START: Only ${currentPropertyCount} properties found, starting from page 1`);
        return 1;
      }
      
    } catch (error) {
      console.error('❌ Error calculating smart resume page:', error);
      return 1; // Fallback to page 1 if calculation fails
    }
  }

  // 🚀 Import individual property to database with WebSocket broadcast
  private async importPropertyToDatabase(propertyData: PropertyData, tenantId: number): Promise<boolean> {
    try {
      // Normalize reference for consistent duplicate checking
      const normalizedRef = this.normalizeReference(propertyData.reference || '');
      
      // 🔧 TENANT-AWARE: Check if property already exists for THIS tenant
      const existing = await db.select()
        .from(properties)
        .where(and(
          eq(properties.tenantId, tenantId),
          eq(properties.reference, normalizedRef)
        ))
        .limit(1);
      
      if (existing.length > 0) {
        console.log(`Property ${propertyData.reference} already exists, skipping`);
        return false;  // Return false for no insertion
      }
      
      // Map property data using existing mapping logic (with normalized reference)
      const mappedProperty = this.mapPropertyToDb(propertyData, tenantId);
      // Use normalized reference for storage
      mappedProperty.reference = normalizedRef;
      
      // Insert property into database
      await db.insert(properties).values([mappedProperty]);
      
      // 📡 Broadcast real-time update via WebSocket
      const { analyticsUpdateService } = await import('./analyticsUpdateService');
      analyticsUpdateService.broadcastAnalyticsUpdate('property', {
        action: 'streaming_import',
        reference: mappedProperty.reference,
        imported: this.currentProgress.propertiesImported,
        total: this.currentProgress.propertiesProcessed,
        realtime: true
      });
      
      return true;  // Return true for successful insertion
      
    } catch (error) {
      console.error('Error importing property to database:', error);
      throw error;
    }
  }

  private async executeIncrementalPythonScraper(tenantId: number): Promise<void> {
    return new Promise(async (resolve, reject) => {
      const scraperPath = path.join(process.cwd(), 'server', 'scrapers');
      const pythonScript = path.join(scraperPath, 'main.py');
      const stateFile = path.join(scraperPath, 'scraper_state.json');

      this.currentProgress.message = 'Executing incremental Python scraper...';
      this.currentProgress.progress = 10;

      // 🔧 CRITICAL FIX: Read state file and resume from correct page
      let startPage = 1;
      try {
        const stateData = await fs.readFile(stateFile, 'utf-8');
        const state = JSON.parse(stateData);
        startPage = state.currentTargetPage || state.lastProcessedPage + 1 || 1;
        console.log(`📖 RESUMING INCREMENTAL: Starting from page ${startPage} (last processed: ${state.lastProcessedPage})`);
      } catch (error) {
        console.log('🆕 NO STATE FILE: Starting incremental scraper from page 1');
        startPage = 1;
      }

      // Call Python script with correct start page
      const pythonArgs = ['--start-page', startPage.toString()];
      this.runningProcess = spawn('python3', [pythonScript, ...pythonArgs], {
        cwd: scraperPath,
        stdio: ['pipe', 'pipe', 'pipe']
      });

      // 🔧 MEMORY FIX: Reset buffer for incremental run
      this.stdoutBuffer = '';

      this.runningProcess.stdout.on('data', async (data) => {
        // 🔧 RELIABILITY FIX: Robust stdout parsing with persistent buffer
        this.stdoutBuffer += data.toString();
        
        // Process only complete lines ending in \n
        const lines = this.stdoutBuffer.split('\n');
        // Keep the last incomplete line in buffer
        this.stdoutBuffer = lines.pop() || '';
        
        for (const line of lines) {
          if (!line.trim()) continue; // Skip empty lines
          
          // 🚀 STREAMING: Handle PROPERTY: lines for immediate import
          if (line.startsWith('PROPERTY:')) {
            try {
              const jsonStr = line.substring(9).trim();
              const propertyData = JSON.parse(jsonStr);
              
              // Import property immediately to database (this already broadcasts)
              const wasImported = await this.importPropertyToDatabase(propertyData, tenantId);
              if (wasImported) {
                this.currentProgress.propertiesImported++;
                console.log(`🏠 Live streaming import: ${propertyData.reference} (${this.currentProgress.propertiesImported} total)`);
              }
              
              // 🔧 BROADCAST FIX: Remove duplicate broadcast - importPropertyToDatabase already broadcasts
              
            } catch (error) {
              console.error('Failed to parse/import PROPERTY JSON:', line.substring(0, 100) + '...', error);
              this.currentProgress.errors.push(`Stream import error: ${error}`);
            }
          }
          
          // Handle PROGRESS messages
          else if (line.startsWith('PROGRESS:') || line.includes('PROGRESS: {')) {
            try {
              let jsonStr = line;
              if (line.startsWith('PROGRESS:')) {
                jsonStr = line.substring(9).trim();
              } else if (line.includes('PROGRESS: {')) {
                jsonStr = line.substring(line.indexOf('PROGRESS: ') + 10).trim();
              }
              
              const progressData = JSON.parse(jsonStr);
              
              // Update progress from Python script
              if (progressData.currentPage && progressData.totalPages) {
                this.currentProgress.progress = Math.min(95, Math.round((progressData.currentPage / progressData.totalPages) * 80 + 10));
              } else if (progressData.progress !== undefined) {
                this.currentProgress.progress = progressData.progress;
              }
              
              if (progressData.propertiesProcessed !== undefined) {
                this.currentProgress.propertiesProcessed = progressData.propertiesProcessed;
              }
              
              this.currentProgress.message = progressData.message || this.currentProgress.message;
              
            } catch (error) {
              console.error('Failed to parse progress JSON:', line, error);
            }
          }
          
          // Handle BATCH_READY messages
          else if (line.startsWith('BATCH_READY:')) {
            try {
              const batchStr = line.substring(12).trim();
              const batchData = JSON.parse(batchStr);
              
              // Import the batch immediately for REAL-TIME UPDATES
              await this.importBatch(batchData.file, tenantId);
              this.currentProgress.batchesProcessed += 1;
              
              // REAL-TIME: Broadcast property update immediately
              const { analyticsUpdateService } = await import('./analyticsUpdateService');
              analyticsUpdateService.broadcastAnalyticsUpdate('property', { 
                action: 'new_properties',
                count: 1, // Each batch typically contains new properties
                tenantId,
                realtime: true
              });
              
              this.currentProgress.message = `✅ LIVE: ${this.currentProgress.propertiesImported} properties in dashboard`;
              
            } catch (error) {
              console.error('Failed to process batch:', line, error);
              this.currentProgress.errors.push(`Batch import error: ${error}`);
            }
          }
        }
      });

      this.runningProcess.stderr.on('data', (data) => {
        // 🔧 MEMORY FIX: Only log errors, don't accumulate indefinitely
        const errorMsg = data.toString();
        if (errorMsg.trim()) {
          console.error('Python stderr:', errorMsg.trim());
        }
      });

      this.runningProcess.on('close', async (code) => {
        if (code === 0) {
          this.currentProgress.progress = 95;
          this.currentProgress.message = 'Python scraping completed successfully';
          
          // CRITICAL FIX: Fallback import if no batches were processed
          if (this.currentProgress.batchesProcessed === 0 && this.currentProgress.propertiesImported === 0) {
            console.log('🔧 FALLBACK IMPORT: No batches processed, importing property_data.json directly');
            try {
              await this.importJsonToDatabase(tenantId);
              this.currentProgress.message = 'Fallback import completed successfully';
            } catch (error: any) {
              console.error('Fallback import failed:', error);
              this.currentProgress.errors.push(`Fallback import failed: ${error.message}`);
            }
          }
          
          resolve();
        } else {
          const error = new Error(`Python scraper failed with code ${code}`);
          reject(error);
        }
      });

      this.runningProcess.on('error', (error) => {
        reject(new Error(`Failed to start Python scraper: ${error.message}`));
      });
    });
  }

  private mapPropertyToDb(property: PropertyData, tenantId: number) {
    // Map user's exact scraper data structure to our database schema
    console.log(`🔍 DEBUG: Mapping property with reference: ${property.reference}`);
    
    const price = this.parsePrice(property.price);
    const lotSizeNum = this.parseArea(property.plot_area);
    
    return {
      tenantId: tenantId,
      reference: property.reference || `unknown-${Date.now()}`, // YOUR scraper's reference field
      sourceUrl: property.url || '',
      title: property.type ? `${property.type} in ${property.town || property.province || 'Spain'}`.trim() : 'Property',
      description: property.description || '',
      price: price.toString(), // 🔧 DATABASE FIX: Always string, never null
      country: property.country || 'Spain',
      state: property.province || '', 
      city: property.town || '',
      bedrooms: this.parseNumber(property.bedrooms),
      bathrooms: this.parseNumber(property.bathrooms),
      squareFeet: this.parseArea(property.build_area),
      lotSize: (lotSizeNum || 0).toString(), // 🔧 DATABASE FIX: Default to "0" if null
      propertyType: property.type || 'unknown',
      images: property.image_urls || [],
      features: [...(property.features || []), ...(property.amenities || [])],
      address: `${property.town || ''} ${property.province || ''}`.trim() || 'Spain',
      status: 'active'
    };
  }

  private async importBatch(batchFile: string, tenantId: number): Promise<void> {
    try {
      const scraperPath = path.join(process.cwd(), 'server', 'scrapers');
      const batchPath = path.join(scraperPath, batchFile);

      // Check if batch file exists
      try {
        await fs.access(batchPath);
      } catch {
        throw new Error(`Batch file not found: ${batchFile}`);
      }

      // Read batch data
      const batchData = await fs.readFile(batchPath, 'utf-8');
      const propertyData: PropertyData[] = JSON.parse(batchData);

      if (!Array.isArray(propertyData)) {
        throw new Error('Invalid batch format: expected array of properties');
      }

      console.log(`🔄 Processing ${propertyData.length} properties from batch import`);

      let imported = 0;
      let skipped = 0;

      for (const property of propertyData) {
        try {
          // Skip only if completely invalid (no reference AND no URL)
          if (!property.reference && !property.url) {
            skipped++;
            continue;
          }

          const mappedProperty = this.mapPropertyToDb(property, tenantId);

          // 🔧 TENANT-AWARE DUPLICATE FIX: Normalize and check for THIS tenant
          const normalizedRef = this.normalizeReference(property.reference || '');
          const existing = await db.select()
            .from(properties)
            .where(and(
              eq(properties.tenantId, tenantId),
              eq(properties.reference, normalizedRef)
            ))
            .limit(1);
          
          if (existing.length > 0) {
            console.log(`DB SKIP: Batch property ${property.reference} already exists in database`);
            skipped++;
            continue;
          }

          // Use normalized reference for storage
          mappedProperty.reference = normalizedRef;
          
          // Insert only NEW properties
          await db.insert(properties).values([mappedProperty]);
          console.log(`✅ Imported NEW batch property: ${property.reference || property.url}`);

          // REAL-TIME: Broadcast each new property immediately
          const { analyticsUpdateService } = await import('./analyticsUpdateService');
          analyticsUpdateService.broadcastAnalyticsUpdate('property', { 
            action: 'new_property',
            property: mappedProperty,
            tenantId,
            realtime: true
          });

          imported++;
          
        } catch (propertyError: any) {
          console.error(`❌ Failed to import property ${property.reference}:`, propertyError?.message);
          skipped++;
        }
      }

      console.log(`📊 Batch import completed: ${imported} NEW properties, ${skipped} duplicates/errors skipped`);
      this.currentProgress.propertiesImported += imported;
      
      // Don't delete property_data.json as it may be used by multiple batches
      if (batchFile !== 'property_data.json') {
        try {
          await fs.unlink(batchPath);
        } catch (cleanupError) {
          console.warn(`Could not clean up batch file ${batchFile}:`, cleanupError);
        }
      }
      
    } catch (error: any) {
      throw new Error(`Batch import failed: ${error?.message || 'Unknown error'}`);
    }
  }

  private async importJsonToDatabase(tenantId: number): Promise<void> {
    try {
      const scraperPath = path.join(process.cwd(), 'server', 'scrapers');
      const jsonPath = path.join(scraperPath, 'property_data.json');

      // Check if JSON file exists
      try {
        await fs.access(jsonPath);
      } catch {
        throw new Error('Property data JSON file not found');
      }

      // Read JSON data
      const jsonData = await fs.readFile(jsonPath, 'utf-8');
      const propertyData: PropertyData[] = JSON.parse(jsonData);

      if (!Array.isArray(propertyData)) {
        throw new Error('Invalid JSON format: expected array of properties');
      }

      console.log(`🚀 Importing ${propertyData.length} properties from JSON database`);
      this.currentProgress.message = `Importing ${propertyData.length} properties to database...`;
      
      let imported = 0;
      let skipped = 0;

      for (const property of propertyData) {
        try {
          // Skip only if completely invalid (no reference AND no URL)
          if (!property.reference && !property.url) {
            skipped++;
            continue;
          }

          const mappedProperty = this.mapPropertyToDb(property, tenantId);

          // 🔧 TENANT-AWARE DUPLICATE FIX: Normalize and check for THIS tenant
          const normalizedRef = this.normalizeReference(property.reference || '');
          const existing = await db.select()
            .from(properties)
            .where(and(
              eq(properties.tenantId, tenantId),
              eq(properties.reference, normalizedRef)
            ))
            .limit(1);
          
          if (existing.length > 0) {
            console.log(`DB SKIP: JSON property ${property.reference} already exists in database`);
            skipped++;
            continue;
          }

          // Use normalized reference for storage
          mappedProperty.reference = normalizedRef;
          
          // Insert only NEW properties
          await db.insert(properties).values([mappedProperty]);
          console.log(`✅ Imported NEW JSON property: ${property.reference || property.url}`);

          // REAL-TIME: Broadcast each new property immediately
          const { analyticsUpdateService } = await import('./analyticsUpdateService');
          analyticsUpdateService.broadcastAnalyticsUpdate('property', { 
            action: 'new_property',
            property: mappedProperty,
            tenantId,
            realtime: true
          });

          imported++;
          
        } catch (propertyError: any) {
          console.error(`❌ Failed to import property ${property.reference}:`, propertyError?.message);
          skipped++;
        }
      }

      console.log(`🎉 JSON IMPORT SUCCESS: ${imported} NEW properties, ${skipped} duplicates/errors skipped`);
      this.currentProgress.propertiesImported += imported;
      
    } catch (error: any) {
      throw new Error(`JSON import failed: ${error?.message || 'Unknown error'}`);
    }
  }


  private parsePrice(priceStr?: string): number {
    if (!priceStr) return 0; // 🔧 DATABASE FIX: Return 0 instead of null
    
    // Remove currency symbols and convert to number
    const cleaned = priceStr.replace(/[€$£,\s]/g, '');
    const number = parseFloat(cleaned);
    return isNaN(number) ? 0 : number; // 🔧 DATABASE FIX: Return 0 instead of null
  }

  private parseNumber(numStr?: string): number | null {
    if (!numStr) return null;
    
    const number = parseInt(numStr);
    return isNaN(number) ? null : number;
  }

  private parseArea(areaStr?: string): number | null {
    if (!areaStr) return null;
    
    // Extract number from strings like "120m²" or "120 m2"
    const match = areaStr.match(/(\d+(?:\.\d+)?)/);
    if (match) {
      const number = parseFloat(match[1]);
      return isNaN(number) ? null : number;
    }
    return null;
  }

  private buildLocation(property: PropertyData): string {
    const parts = [property.town, property.province, property.country].filter(Boolean);
    return parts.join(', ') || 'Spain';
  }

  async stopScraper(): Promise<void> {
    if (this.currentProgress.status === 'running') {
      // Kill the running Python process if it exists
      if (this.runningProcess) {
        try {
          this.runningProcess.kill('SIGTERM');
          console.log('🛑 Python scraper process terminated');
        } catch (error) {
          console.error('Error killing Python process:', error);
          try {
            this.runningProcess.kill('SIGKILL');
          } catch (killError) {
            console.error('Error force-killing Python process:', killError);
          }
        }
        this.runningProcess = undefined;
      }
      
      this.currentProgress.status = 'error';
      this.currentProgress.message = `Scraper stopped by user after ${this.currentProgress.propertiesImported} imports${this.currentProgress.incremental ? ` in ${this.currentProgress.batchesProcessed} batches` : ''}`;
      this.currentProgress.endTime = new Date();
    }
  }

  // Direct JSON import method
  // CRITICAL: Direct property import for real-time updates
  // Property mapping method that was missing
  private mapToPropertyFormat(property: any, tenantId: number): any {
    return {
      tenantId,
      reference: property.reference || 'UNKNOWN',
      title: property.title || 'Property',
      description: property.description || '',
      price: property.price || 0,
      location: property.location || '',
      city: property.location || '',
      state: '',
      country: 'Spain',
      propertyType: property.propertyType || 'Property',
      bedrooms: property.bedrooms || 0,
      bathrooms: property.bathrooms || 0,
      squareFeet: property.size || 0,
      lotSize: 0,
      yearBuilt: null,
      images: property.images || [],
      features: [],
      sourceUrl: '',
      isActive: true,
      createdAt: new Date(),
      updatedAt: new Date()
    };
  }

  // Missing insertOrUpdateProperty method that was causing the bug
  private async insertOrUpdateProperty(propertyData: any): Promise<void> {
    try {
      // Use storage to create the property (this will handle insert/update logic)
      const { storage } = await import('../storage');
      await storage.createProperty(propertyData);
    } catch (error: any) {
      throw new Error(`Failed to insert property: ${error.message}`);
    }
  }

  async importPropertiesDirectly(properties: any[], tenantId: number): Promise<{ imported: number; skipped: number; total: number }> {
    console.log(`🔄 Direct property import: ${properties.length} properties for tenant ${tenantId}`);
    
    let imported = 0;
    let skipped = 0;
    
    try {
      for (const property of properties) {
        try {
          const mappedProperty = this.mapToPropertyFormat(property, tenantId);
          if (!mappedProperty) {
            console.warn(`⚠️ Skipping property: ${property.reference} - mapping failed`);
            skipped++;
            continue;
          }
          
          await this.insertOrUpdateProperty(mappedProperty);
          imported++;
          console.log(`✅ Imported: ${property.reference}`);
          
        } catch (error: any) {
          console.error(`❌ Failed to import property ${property.reference}:`, error.message);
          skipped++;
        }
      }
      
      console.log(`🎉 Direct import complete: ${imported} imported, ${skipped} skipped`);
      return { imported, skipped, total: properties.length };
      
    } catch (error: any) {
      console.error('❌ Direct properties import failed:', error);
      throw new Error(`Direct import failed: ${error.message}`);
    }
  }

  async importJsonDirectly(tenantId: number): Promise<{ imported: number; skipped: number; total: number }> {
    console.log(`🔄 Starting direct JSON import for tenant ${tenantId}`);
    
    // Reset counters
    this.currentProgress.propertiesImported = 0;
    
    try {
      await this.importJsonToDatabase(tenantId);
      console.log(`✅ JSON import completed: ${this.currentProgress.propertiesImported} imported`);
    } catch (error) {
      console.error(`❌ JSON import failed:`, error);
      throw error;
    }
    
    return {
      imported: this.currentProgress.propertiesImported,
      skipped: 0, // Will be calculated in importJsonToDatabase
      total: this.currentProgress.propertiesImported
    };
  }
}

export const pythonScraperService = PythonScraperService.getInstance();