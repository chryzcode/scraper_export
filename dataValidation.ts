/**
 * IMOVA.AI - Data Validation Middleware
 * Prevents insertion of mock/fake data into the system
 */

import { Request, Response, NextFunction } from 'express';

// Patterns that indicate fake/mock/test data
const FORBIDDEN_PATTERNS = [
  /test\./i,
  /fake/i,
  /mock/i,
  /sample/i,
  /demo/i,
  /REF-\d+/i,  // REF- prefixed references (not Marshall Spain format)
  /john\.?doe/i,
  /jane\.?doe/i,
  /test\.?user/i,
  /example\.com/i,
  /localhost/i,
  /@test\./i
];

export function validateNoMockData(req: Request, res: Response, next: NextFunction) {
  const body = req.body;
  
  // Check all string values in request body
  function checkForFakeData(obj: any, path = ''): string | null {
    for (const [key, value] of Object.entries(obj)) {
      const currentPath = path ? `${path}.${key}` : key;
      
      if (typeof value === 'string') {
        for (const pattern of FORBIDDEN_PATTERNS) {
          if (pattern.test(value)) {
            return `Fake/mock data detected in ${currentPath}: "${value}"`;
          }
        }
      } else if (typeof value === 'object' && value !== null) {
        const nestedResult = checkForFakeData(value, currentPath);
        if (nestedResult) return nestedResult;
      }
    }
    return null;
  }
  
  const violation = checkForFakeData(body);
  if (violation) {
    return res.status(400).json({
      error: 'Mock data not allowed',
      message: violation,
      code: 'FAKE_DATA_REJECTED'
    });
  }
  
  next();
}

// Middleware for property creation
export function validatePropertyData(req: Request, res: Response, next: NextFunction) {
  const { reference, title, description } = req.body;
  
  // Ensure Marshall Spain reference format
  if (reference) {
    if (reference.startsWith('REF-')) {
      return res.status(400).json({
        error: 'Invalid reference format',
        message: 'Marshall Spain properties do not use REF- prefix',
        code: 'INVALID_REFERENCE_FORMAT'
      });
    }
    
    if (!/^[A-Z0-9\-]+$/i.test(reference)) {
      return res.status(400).json({
        error: 'Invalid reference format',
        message: 'Reference contains invalid characters',
        code: 'INVALID_REFERENCE_FORMAT'
      });
    }
  }
  
  next();
}

// Middleware for lead creation
export function validateLeadData(req: Request, res: Response, next: NextFunction) {
  const { email, name } = req.body;
  
  // Block obvious test emails
  if (email) {
    const testPatterns = [
      /test\./i,
      /fake/i,
      /demo/i,
      /sample/i,
      /@test\./i,
      /@example\./i,
      /@localhost/i
    ];
    
    for (const pattern of testPatterns) {
      if (pattern.test(email)) {
        return res.status(400).json({
          error: 'Test email not allowed',
          message: `Email "${email}" appears to be test data`,
          code: 'TEST_EMAIL_REJECTED'
        });
      }
    }
  }
  
  next();
}