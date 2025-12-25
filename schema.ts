import { pgTable, text, serial, integer, boolean, timestamp, decimal, json, uuid } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";
import { relations } from "drizzle-orm";

// Tenants table for multi-tenant architecture
export const tenants = pgTable("tenants", {
  id: serial("id").primaryKey(),
  tenantId: text("tenant_id").notNull().unique(), // alphanumeric ID like "abc123def456"
  name: text("name").notNull(),
  slug: text("slug").notNull().unique(), // URL-friendly identifier
  domain: text("domain"), // Custom domain if available
  email: text("email").notNull(),
  stripeCustomerId: text("stripe_customer_id"),
  stripeSubscriptionId: text("stripe_subscription_id"),
  subscriptionStatus: text("subscription_status").default("trial"), // trial, active, cancelled, past_due
  subscriptionPlan: text("subscription_plan").default("starter"), // starter, professional, enterprise
  enabledLanguages: text("enabled_languages").array().default(["en"]), // Array of language codes
  multilingualPlan: text("multilingual_plan"), // starter_2, business_4, complete_all
  emailLogoUrl: text("email_logo_url"), // URL to company logo for email signatures
  companyName: text("company_name"), // Company name for branding
  logoHeight: integer("logo_height").default(80), // Logo height in pixels for email branding
  // Contact details for standardized signature
  contactPersonName: text("contact_person_name"), // Name of contact person
  contactPhone: text("contact_phone"), // Phone number
  contactEmail: text("contact_email"), // Email address
  website: text("website"), // Website URL  
  emailButtonColor: text("email_button_color").default("#FF6B35"), // Hex color for email template buttons
  // WordPress Shortcode Integration
  wordpressUrl: text("wordpress_url"), // WordPress site URL for shortcode integration
  wordpressUsername: text("wordpress_username"), // WordPress username 
  wordpressPassword: text("wordpress_password"), // WordPress application password
  isActive: boolean("is_active").default(true),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

// Users table (tenant admins and users)
export const users = pgTable("users", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  username: text("username").notNull(),
  email: text("email").notNull(),
  password: text("password").notNull(),
  role: text("role").default("admin").notNull(), // admin, user
  isActive: boolean("is_active").default(true),
  createdAt: timestamp("created_at").defaultNow(),
});

// Properties table - matches actual database structure
export const properties = pgTable("properties", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  title: text("title"),
  description: text("description"),
  address: text("address"),
  city: text("city"), // town from user's scraper
  state: text("state"), // province from user's scraper  
  country: text("country"), // country from user's scraper
  zipCode: text("zip_code"),
  price: decimal("price", { precision: 12, scale: 2 }),
  propertyType: text("property_type"), // type from user's scraper
  bedrooms: integer("bedrooms"),
  bathrooms: integer("bathrooms"), 
  squareFeet: integer("square_feet"), // build_area from user's scraper
  lotSize: decimal("lot_size", { precision: 12, scale: 2 }), // plot_area from user's scraper
  yearBuilt: integer("year_built"),
  status: text("status"),
  features: json("features").$type<string[]>(), // features + amenities from user's scraper
  images: json("images").$type<string[]>(), // image_urls from user's scraper
  mlsId: text("mls_id"),
  syncStatus: text("sync_status"),
  syncedAt: timestamp("synced_at"),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
  sourceUrl: text("source_url"), // url from user's scraper
  contactUrl: text("contact_url"),
  reference: text("reference").notNull().unique(), // Marshall Spain reference numbers - primary identifier
});

// XML Feed Sources table for managing property feed sources
export const xmlFeedSources = pgTable("xml_feed_sources", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  name: text("name").notNull(),
  url: text("url").notNull(),
  isActive: boolean("is_active").default(true),
  status: text("status").default("pending"), // pending, success, error, importing
  lastImportAttempt: timestamp("last_import_attempt"),
  lastSuccessfulImport: timestamp("last_successful_import"),
  lastImportDuration: integer("last_import_duration"), // in milliseconds
  propertiesCount: integer("properties_count").default(0),
  errorMessage: text("error_message"),
  requiresAuth: boolean("requires_auth").default(false),
  authType: text("auth_type"), // basic, bearer, custom
  authCredentials: text("auth_credentials"), // encrypted credentials
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

// Web Scraping Sources table for managing scraping configurations
export const webScrapingSources = pgTable("web_scraping_sources", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  name: text("name").notNull(),
  baseUrl: text("base_url").notNull(), // Base URL for scraping
  searchUrl: text("search_url").notNull(), // Full search URL with parameters
  selectors: json("selectors").$type<{
    title: string;
    price: string;
    location: string;
    reference: string;
    image: string;
    detailLink: string;
    pagination?: string;
  }>().notNull(),
  paginationConfig: json("pagination_config").$type<{
    type: 'url_param' | 'next_button' | 'page_numbers';
    pageParam?: string; // e.g., 'page' for ?page=1
    maxPages?: number;
    nextSelector?: string;
  }>(),
  isActive: boolean("is_active").default(true),
  status: text("status").default("pending"), // pending, success, error, scraping
  lastScrapeAttempt: timestamp("last_scrape_attempt"),
  lastSuccessfulScrape: timestamp("last_successful_scrape"),
  lastScrapeDuration: integer("last_scrape_duration"), // in milliseconds
  propertiesCount: integer("properties_count").default(0),
  errorMessage: text("error_message"),
  scrapeInterval: integer("scrape_interval").default(720), // minutes (12 hours default)
  nextScrapeAt: timestamp("next_scrape_at"),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

// Chat sessions table
export const chatSessions = pgTable("chat_sessions", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  sessionId: uuid("session_id").notNull().unique(),
  leadId: integer("lead_id").references(() => leads.id),
  propertyId: integer("property_id").references(() => properties.id),
  messages: json("messages").$type<Array<{
    role: 'user' | 'assistant';
    content: string;
    timestamp: string;
  }>>().default([]),
  psychProfile: json("psych_profile").$type<{
    motivation: 'family' | 'investment' | 'status' | 'lifestyle';
    confidence: number;
    urgency: 'low' | 'medium' | 'high';
    budget_range: string;
    preferences: string[];
  }>(),
  leadScore: integer("lead_score"), // 0-100 scoring
  isActive: boolean("is_active").default(true),
  startedAt: timestamp("started_at").defaultNow(),
  lastActivity: timestamp("last_activity").defaultNow(),
});

// Leads table
export const leads = pgTable("leads", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  name: text("name"),
  email: text("email"),
  phone: text("phone"),
  source: text("source").default("chat_widget"), // chat_widget, manual, import
  status: text("status").default("new"), // new, contacted, qualified, converted, lost
  priority: text("priority").default("medium"), // low, medium, high, hot
  score: integer("score"), // Lead scoring 0-100
  interests: json("interests").$type<string[]>(), // Array of interested property types/locations
  budget: decimal("budget", { precision: 12, scale: 2 }),
  timeframe: text("timeframe"), // immediate, 3-months, 6-months, 1-year
  notes: text("notes"),
  psychProfile: json("psych_profile").$type<{
    motivation: 'family' | 'investment' | 'status' | 'lifestyle';
    confidence: number;
    emotional_triggers: string[];
    communication_style: string;
  }>(),
  lastContact: timestamp("last_contact"),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

// Usage tracking for billing
export const usageTracking = pgTable("usage_tracking", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  month: text("month").notNull(), // YYYY-MM format
  chatSessions: integer("chat_sessions").default(0),
  leads: integer("leads").default(0),
  properties: integer("properties").default(0),
  apiCalls: integer("api_calls").default(0),
  storageUsed: decimal("storage_used", { precision: 10, scale: 2 }).default("0"), // in MB
  createdAt: timestamp("created_at").defaultNow(),
});

// Widget customizations
export const widgetSettings = pgTable("widget_settings", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  primaryColor: text("primary_color").default("#FF5722"),
  welcomeMessage: text("welcome_message").default("Hi! How can I help you find your perfect property?"),
  position: text("position").default("bottom-right"), // bottom-right, bottom-left, etc.
  isEnabled: boolean("is_enabled").default(true),
  customCss: text("custom_css"),
  allowedDomains: json("allowed_domains").$type<string[]>(),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

export const apiIntegrations = pgTable("api_integrations", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  platform: text("platform").notNull(), // 'immonet', 'immoscout', 'custom'
  apiKey: text("api_key").notNull(),
  apiSecret: text("api_secret"), // For OAuth platforms like ImmoScout24
  isActive: boolean("is_active").default(true),
  autoSyncEnabled: boolean("auto_sync_enabled").default(false),
  syncFrequency: text("sync_frequency").default("daily"), // 'daily', 'weekly', 'monthly'
  nextSyncAt: timestamp("next_sync_at"),
  lastSyncAt: timestamp("last_sync_at"),
  syncedCount: integer("synced_count").default(0),
  syncError: text("sync_error"),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow()
});

export const syncHistory = pgTable("sync_history", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  integrationId: integer("integration_id").references(() => apiIntegrations.id),
  platform: text("platform").notNull(),
  status: text("status").notNull(), // 'success', 'error', 'partial'
  propertiesImported: integer("properties_imported").default(0),
  propertiesUpdated: integer("properties_updated").default(0),
  propertiesSkipped: integer("properties_skipped").default(0),
  errorMessage: text("error_message"),
  startedAt: timestamp("started_at").notNull(),
  completedAt: timestamp("completed_at"),
  triggeredBy: text("triggered_by").default("manual"), // 'manual', 'scheduled'
  createdAt: timestamp("created_at").defaultNow()
});

// Email Inbox table for processing incoming emails
export const emailInbox = pgTable("email_inbox", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  emailUniqueId: text("email_unique_id").notNull().unique(), // Human-readable ID (letters+numbers)
  messageId: text("message_id").notNull().unique(), // Unique email identifier
  threadId: text("thread_id"), // Groups emails by conversation thread
  source: text("source").notNull(), // green_acres, media_lista, pink_spain
  subject: text("subject").notNull(),
  fromEmail: text("from_email").notNull(),
  fromName: text("from_name"),
  toEmail: text("to_email"), // Recipient email
  body: text("body").notNull(),
  originalLanguage: text("original_language"), // detected language
  translatedBody: text("translated_body"), // English translation if needed
  status: text("status").default("pending"), // pending, processed, error
  direction: text("direction").default("incoming"), // incoming, outgoing
  processingError: text("processing_error"),
  extractedData: json("extracted_data").$type<{
    firstName?: string;
    lastName?: string;
    phone?: string;
    email?: string;
    language?: string;
    country?: string;
    propertyRequirements?: string;
    location?: string;
    priceRange?: string;
    propertyType?: string;
    leadNumber?: string;
    motivation?: string;
    confidence?: number;
    error?: string;
  }>(),
  // Workflow status tracking
  workflowStatus: text("workflow_status"),
  emailSent: boolean("email_sent").default(false),
  emailSentAt: timestamp("email_sent_at"),
  alphashareUploaded: boolean("alphashare_uploaded").default(false),
  alphashareUploadedAt: timestamp("alphashare_uploaded_at"),
  
  // Lead association
  leadId: integer("lead_id").references(() => leads.id),
  propertyMatched: boolean("property_matched").default(false),
  autoReplyStatus: text("auto_reply_status"),
  
  // Email flags
  isRead: boolean("is_read").default(false),
  priority: text("priority").default("medium"),
  
  createdAt: timestamp("created_at").defaultNow(),
  processedAt: timestamp("processed_at"),
  processed: boolean("processed").default(false),
});

// CRM Journal entries for Alpha Share integration
export const crmJournal = pgTable("crm_journal", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  leadId: integer("lead_id").references(() => leads.id),
  emailId: integer("email_id").references(() => emailInbox.id),
  entryType: text("entry_type").notNull(), // email, response, property_suggestion, task
  title: text("title").notNull(),
  content: text("content").notNull(),
  originalLanguage: text("original_language"),
  translatedContent: text("translated_content"),
  suggestedProperties: json("suggested_properties").$type<Array<{
    propertyId: number;
    title: string;
    price: string;
    link: string;
    matchingScore: number;
  }>>(),
  crmSyncStatus: text("crm_sync_status").default("pending"), // pending, synced, error
  crmSyncedAt: timestamp("crm_synced_at"),
  createdAt: timestamp("created_at").defaultNow(),
});

// Call Logs for Voice AI (Retell) integration
export const callLogs = pgTable("call_logs", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  callId: text("call_id").notNull().unique(), // Retell call ID
  agentId: text("agent_id"), // Retell agent ID
  customerPhone: text("customer_phone"),
  customerName: text("customer_name"),
  callDurationSeconds: integer("call_duration_seconds"),
  callStatus: text("call_status"), // completed, failed, etc.
  summary: text("summary"),
  inquiryType: text("inquiry_type"),
  propertyInterest: text("property_interest"),
  leadQuality: text("lead_quality"), // high, medium, low
  nextActions: text("next_actions"),
  sentiment: text("sentiment"), // positive, neutral, negative
  callTranscript: text("call_transcript"),
  startedAt: timestamp("started_at"),
  endedAt: timestamp("ended_at"),
  createdAt: timestamp("created_at").defaultNow(),
});

// CRM Agenda/Tasks for Alpha Share integration
export const crmAgenda = pgTable("crm_agenda", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  leadId: integer("lead_id").references(() => leads.id),
  emailId: integer("email_id").references(() => emailInbox.id),
  title: text("title").notNull(),
  description: text("description"),
  priority: text("priority").default("medium"), // low, medium, high
  status: text("status").default("open"), // open, in_progress, completed, cancelled
  assignedTo: text("assigned_to"), // User name or ID
  dueDate: timestamp("due_date"),
  reminderDate: timestamp("reminder_date"),
  crmSyncStatus: text("crm_sync_status").default("pending"), // pending, synced, error
  crmSyncedAt: timestamp("crm_synced_at"),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

// Email Templates for automated responses
export const emailTemplates = pgTable("email_templates", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  name: text("name").notNull(),
  language: text("language").notNull(), // en, es, de, fr, nl, pt, ru, zh
  subject: text("subject").notNull(),
  body: text("body").notNull(),
  isDefault: boolean("is_default").default(false),
  isActive: boolean("is_active").default(true),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

// Email Accounts for IMAP/POP3 integration
export const emailAccounts = pgTable("email_accounts", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  name: text("name").notNull(),
  email: text("email").notNull(),
  provider: text("provider").notNull(), // imap, pop3, gmail, outlook
  imapHost: text("imap_host"),
  imapPort: integer("imap_port"),
  imapSecure: boolean("imap_secure").default(true),
  username: text("username").notNull(),
  password: text("password").notNull(), // encrypted
  isActive: boolean("is_active").default(true),
  lastSync: timestamp("last_sync"),
  syncInterval: integer("sync_interval").default(300), // seconds
  targetLanguage: text("target_language").default("en"), // Target language for translations
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

// Relations
export const tenantsRelations = relations(tenants, ({ many }) => ({
  users: many(users),
  properties: many(properties),
  leads: many(leads),
  chatSessions: many(chatSessions),
  usageTracking: many(usageTracking),
  widgetSettings: many(widgetSettings),
  apiIntegrations: many(apiIntegrations),
  syncHistory: many(syncHistory),
  emailInbox: many(emailInbox),
  crmJournal: many(crmJournal),
  crmAgenda: many(crmAgenda),
  emailTemplates: many(emailTemplates),
  emailAccounts: many(emailAccounts),
  emailDomainRedirects: many(emailDomainRedirects),
}));

export const usersRelations = relations(users, ({ one }) => ({
  tenant: one(tenants, {
    fields: [users.tenantId],
    references: [tenants.id],
  }),
}));

export const propertiesRelations = relations(properties, ({ one, many }) => ({
  tenant: one(tenants, {
    fields: [properties.tenantId],
    references: [tenants.id],
  }),
  chatSessions: many(chatSessions),
}));

export const leadsRelations = relations(leads, ({ one, many }) => ({
  tenant: one(tenants, {
    fields: [leads.tenantId],
    references: [tenants.id],
  }),
  chatSessions: many(chatSessions),
  crmJournal: many(crmJournal),
  crmAgenda: many(crmAgenda),
}));

export const chatSessionsRelations = relations(chatSessions, ({ one }) => ({
  tenant: one(tenants, {
    fields: [chatSessions.tenantId],
    references: [tenants.id],
  }),
  lead: one(leads, {
    fields: [chatSessions.leadId],
    references: [leads.id],
  }),
  property: one(properties, {
    fields: [chatSessions.propertyId],
    references: [properties.id],
  }),
}));

export const apiIntegrationsRelations = relations(apiIntegrations, ({ one, many }) => ({
  tenant: one(tenants, {
    fields: [apiIntegrations.tenantId],
    references: [tenants.id],
  }),
  syncHistory: many(syncHistory),
}));

export const syncHistoryRelations = relations(syncHistory, ({ one }) => ({
  tenant: one(tenants, {
    fields: [syncHistory.tenantId],
    references: [tenants.id],
  }),
  integration: one(apiIntegrations, {
    fields: [syncHistory.integrationId],
    references: [apiIntegrations.id],
  }),
}));

export const emailInboxRelations = relations(emailInbox, ({ one, many }) => ({
  tenant: one(tenants, {
    fields: [emailInbox.tenantId],
    references: [tenants.id],
  }),
  crmJournal: many(crmJournal),
  crmAgenda: many(crmAgenda),
}));

export const crmJournalRelations = relations(crmJournal, ({ one }) => ({
  tenant: one(tenants, {
    fields: [crmJournal.tenantId],
    references: [tenants.id],
  }),
  lead: one(leads, {
    fields: [crmJournal.leadId],
    references: [leads.id],
  }),
  email: one(emailInbox, {
    fields: [crmJournal.emailId],
    references: [emailInbox.id],
  }),
}));

export const crmAgendaRelations = relations(crmAgenda, ({ one }) => ({
  tenant: one(tenants, {
    fields: [crmAgenda.tenantId],
    references: [tenants.id],
  }),
  lead: one(leads, {
    fields: [crmAgenda.leadId],
    references: [leads.id],
  }),
  email: one(emailInbox, {
    fields: [crmAgenda.emailId],
    references: [emailInbox.id],
  }),
}));

export const emailTemplatesRelations = relations(emailTemplates, ({ one }) => ({
  tenant: one(tenants, {
    fields: [emailTemplates.tenantId],
    references: [tenants.id],
  }),
}));

export const emailAccountsRelations = relations(emailAccounts, ({ one }) => ({
  tenant: one(tenants, {
    fields: [emailAccounts.tenantId],
    references: [tenants.id],
  }),
}));

// Email Domain Redirects table for handling automatic email redirection
export const emailDomainRedirects = pgTable("email_domain_redirects", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  domain: text("domain").notNull(), // Domain to redirect from (e.g., "kyero.com")
  description: text("description"), // Optional description for the domain
  isActive: boolean("is_active").default(true),
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

export const emailDomainRedirectsRelations = relations(emailDomainRedirects, ({ one }) => ({
  tenant: one(tenants, {
    fields: [emailDomainRedirects.tenantId],
    references: [tenants.id],
  }),
}));

export const webScrapingSourcesRelations = relations(webScrapingSources, ({ one }) => ({
  tenant: one(tenants, {
    fields: [webScrapingSources.tenantId],
    references: [tenants.id],
  }),
}));

// Insert schemas
export const insertTenantSchema = createInsertSchema(tenants).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export const insertUserSchema = createInsertSchema(users).omit({
  id: true,
  createdAt: true,
});

export const insertPropertySchemaOld = createInsertSchema(properties).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export const insertLeadSchema = createInsertSchema(leads).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export const insertChatSessionSchema = createInsertSchema(chatSessions).omit({
  id: true,
  startedAt: true,
  lastActivity: true,
});

export const insertWidgetSettingsSchema = createInsertSchema(widgetSettings).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export const insertApiIntegrationSchema = createInsertSchema(apiIntegrations).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export const insertSyncHistorySchema = createInsertSchema(syncHistory).omit({
  id: true,
  createdAt: true,
});

export const insertEmailInboxSchema = createInsertSchema(emailInbox).omit({
  id: true,
  createdAt: true,
  processedAt: true,
});

export const insertCrmJournalSchema = createInsertSchema(crmJournal).omit({
  id: true,
  createdAt: true,
  crmSyncedAt: true,
});

export const insertCrmAgendaSchema = createInsertSchema(crmAgenda).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
  crmSyncedAt: true,
});

export const insertEmailTemplateSchema = createInsertSchema(emailTemplates).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export const insertEmailAccountSchema = createInsertSchema(emailAccounts).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
  lastSync: true,
});

export const insertXmlFeedSourceSchema = createInsertSchema(xmlFeedSources).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
  lastImportAttempt: true,
  lastSuccessfulImport: true,
  lastImportDuration: true,
  propertiesCount: true,
  errorMessage: true,
});

export const insertEmailDomainRedirectSchema = createInsertSchema(emailDomainRedirects).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export const insertWebScrapingSourceSchema = createInsertSchema(webScrapingSources).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
  lastScrapeAttempt: true,
  lastSuccessfulScrape: true,
  lastScrapeDuration: true,
  propertiesCount: true,
  errorMessage: true,
  nextScrapeAt: true,
});

// Types
export type Tenant = typeof tenants.$inferSelect;
export type InsertTenant = z.infer<typeof insertTenantSchema>;
export type User = typeof users.$inferSelect;
export type InsertUser = z.infer<typeof insertUserSchema>;
export type Property = typeof properties.$inferSelect;
export type InsertProperty = z.infer<typeof insertPropertySchema>;
export type Lead = typeof leads.$inferSelect;
export type InsertLead = z.infer<typeof insertLeadSchema>;
export type ChatSession = typeof chatSessions.$inferSelect;
export type InsertChatSession = z.infer<typeof insertChatSessionSchema>;
export type WidgetSettings = typeof widgetSettings.$inferSelect;
export type InsertWidgetSettings = z.infer<typeof insertWidgetSettingsSchema>;
export type UsageTracking = typeof usageTracking.$inferSelect;
export type ApiIntegration = typeof apiIntegrations.$inferSelect;
export type InsertApiIntegration = z.infer<typeof insertApiIntegrationSchema>;
export type SyncHistory = typeof syncHistory.$inferSelect;
export type InsertSyncHistory = z.infer<typeof insertSyncHistorySchema>;
export type EmailInbox = typeof emailInbox.$inferSelect;
export type InsertEmailInbox = z.infer<typeof insertEmailInboxSchema>;
export type CrmJournal = typeof crmJournal.$inferSelect;
export type InsertCrmJournal = z.infer<typeof insertCrmJournalSchema>;
export type CrmAgenda = typeof crmAgenda.$inferSelect;
export type InsertCrmAgenda = z.infer<typeof insertCrmAgendaSchema>;
export type EmailTemplate = typeof emailTemplates.$inferSelect;
export type InsertEmailTemplate = z.infer<typeof insertEmailTemplateSchema>;
export type EmailAccount = typeof emailAccounts.$inferSelect;
export type InsertEmailAccount = z.infer<typeof insertEmailAccountSchema>;
export type XmlFeedSource = typeof xmlFeedSources.$inferSelect;
export type InsertXmlFeedSource = z.infer<typeof insertXmlFeedSourceSchema>;
export type EmailDomainRedirect = typeof emailDomainRedirects.$inferSelect;
export type InsertEmailDomainRedirect = z.infer<typeof insertEmailDomainRedirectSchema>;
export type WebScrapingSource = typeof webScrapingSources.$inferSelect;
export type InsertWebScrapingSource = z.infer<typeof insertWebScrapingSourceSchema>;

// Email Response Configuration Table  
export const emailResponseConfigs = pgTable('email_response_configs', {
  id: serial('id').primaryKey(),
  tenantId: integer('tenant_id').notNull().references(() => tenants.id, { onDelete: 'cascade' }),
  enabled: boolean('enabled').default(true),
  delayType: text('delay_type').notNull().default('IMMEDIATE'), // DISABLED, IMMEDIATE, ONE_MINUTE, FIVE_MINUTES, THIRTY_MINUTES
  delayMs: integer('delay_ms').notNull().default(1000),
  createdAt: timestamp('created_at').defaultNow(),
  updatedAt: timestamp('updated_at').defaultNow(),
});

export const insertEmailResponseConfigSchema = createInsertSchema(emailResponseConfigs).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export type InsertEmailResponseConfig = z.infer<typeof insertEmailResponseConfigSchema>;
export type SelectEmailResponseConfig = typeof emailResponseConfigs.$inferSelect;

// Property Ads table for Meta/Google campaign ad generation
export const propertyAds = pgTable("property_ads", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  propertyUrl: text("property_url").notNull(), // Original property URL (e.g. marshallsspain.com/property/xxx)
  platform: text("platform").notNull(), // meta, google, both
  adContent: json("ad_content").$type<{
    headline: string;
    description: string;
    callToAction: string;
    targeting?: {
      meta?: {
        demographic: string;
        location: string;
        interests: string[];
      };
      google?: {
        keywords: string[];
      };
    };
  }>().notNull(),
  
  status: text("status").default("active"), // active, archived
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

// Property Ads Schema Types
export const insertPropertyAdSchema = createInsertSchema(propertyAds).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export type PropertyAd = typeof propertyAds.$inferSelect;
export type InsertPropertyAd = z.infer<typeof insertPropertyAdSchema>;

// Marshall Spain Property schema types
export const insertPropertySchema = createInsertSchema(properties).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
  scrapedAt: true,
  lastSeenAt: true,
});

export type Property = typeof properties.$inferSelect;
export type InsertProperty = z.infer<typeof insertPropertySchema>;

// Voice AI call summaries table for storing conversation analysis
export const callSummaries = pgTable("call_summaries", {
  id: serial("id").primaryKey(),
  tenantId: integer("tenant_id").references(() => tenants.id).notNull(),
  callId: text("call_id").notNull().unique(), // Retell call ID
  agentId: text("agent_id").notNull(), // Retell agent ID
  customerPhone: text("customer_phone"), // Caller's phone number
  callDurationSeconds: integer("call_duration_seconds"), // Call duration in seconds
  callStatus: text("call_status"), // completed, failed, abandoned
  summary: text("summary"), // AI-generated summary of the conversation
  customerName: text("customer_name"), // Extracted customer name
  inquiryType: text("inquiry_type"), // property_viewing, general_info, etc.
  propertyInterest: text("property_interest"), // Mentioned property references
  leadQuality: text("lead_quality"), // high, medium, low
  nextActions: json("next_actions").$type<string[]>(), // Array of follow-up actions
  sentiment: text("sentiment"), // positive, neutral, negative
  callTranscript: text("call_transcript"), // Full conversation transcript
  startedAt: timestamp("started_at"), // Call start time
  endedAt: timestamp("ended_at"), // Call end time
  createdAt: timestamp("created_at").defaultNow(),
  updatedAt: timestamp("updated_at").defaultNow(),
});

export const insertCallSummarySchema = createInsertSchema(callSummaries).omit({
  id: true,
  createdAt: true,
  updatedAt: true,
});

export type CallSummary = typeof callSummaries.$inferSelect;
export type InsertCallSummary = z.infer<typeof insertCallSummarySchema>;
