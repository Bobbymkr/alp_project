/**
 * Phase 1 Validation Test Suite
 * Comprehensive testing of Foundation layer
 */

import * as fs from 'fs';
import * as path from 'path';

interface TestResult {
  name: string;
  passed: boolean;
  error?: string;
}

class Phase1Validator {
  private results: TestResult[] = [];
  private basePath: string;

  constructor(basePath: string) {
    this.basePath = basePath;
  }

  async runAllTests(): Promise<void> {
    console.log('='.repeat(70));
    console.log('PHASE 1 VALIDATION: Foundation & Architecture');
    console.log('='.repeat(70));
    console.log();

    // Run all validation tests
    await this.testDirectoryStructure();
    await this.testTypeScriptConfig();
    await this.testViteConfig();
    await this.testPackageJson();
    await this.testCoreFiles();
    await this.testTypeDefinitions();
    await this.testModuleImports();

    // Print results
    this.printResults();
  }

  private addResult(name: string, passed: boolean, error?: string): void {
    this.results.push({ name, passed, error });
  }

  private async testDirectoryStructure(): Promise<void> {
    console.log('Testing Directory Structure...');

    const requiredDirs = [
      'src',
      'src/core',
      'src/core/api',
      'src/core/state',
      'src/core/events',
      'src/core/utils',
      'src/design-system',
      'src/design-system/tokens',
      'public',
      'tests'
    ];

    for (const dir of requiredDirs) {
      const fullPath = path.join(this.basePath, dir);
      if (fs.existsSync(fullPath)) {
        this.addResult(`Directory: ${dir}`, true);
      } else {
        this.addResult(`Directory: ${dir}`, false, 'Directory not found');
      }
    }
  }

  private async testTypeScriptConfig(): Promise<void> {
    console.log('Testing TypeScript Configuration...');

    const tsConfigPath = path.join(this.basePath, 'tsconfig.json');
    
    if (!fs.existsSync(tsConfigPath)) {
      this.addResult('tsconfig.json exists', false, 'File not found');
      return;
    }

    try {
      const content = fs.readFileSync(tsConfigPath, 'utf-8');
      const config = JSON.parse(content);

      // Check strict mode
      if (config.compilerOptions?.strict === true) {
        this.addResult('Strict mode enabled', true);
      } else {
        this.addResult('Strict mode enabled', false, 'strict: true not set');
      }

      // Check module type
      if (config.compilerOptions?.module === 'ESNext') {
        this.addResult('ES Modules configured', true);
      } else {
        this.addResult('ES Modules configured', false, 'module: ESNext not set');
      }

      // Check noEmit
      if (config.compilerOptions?.noEmit === true) {
        this.addResult('noEmit enabled', true);
      } else {
        this.addResult('noEmit enabled', false, 'noEmit: true not set');
      }

      this.addResult('tsconfig.json valid', true);
    } catch (error) {
      this.addResult('tsconfig.json valid', false, `Parse error: ${(error as Error).message}`);
    }
  }

  private async testViteConfig(): Promise<void> {
    console.log('Testing Vite Configuration...');

    const viteConfigPath = path.join(this.basePath, 'vite.config.ts');
    
    if (!fs.existsSync(viteConfigPath)) {
      this.addResult('vite.config.ts exists', false, 'File not found');
      return;
    }

    const content = fs.readFileSync(viteConfigPath, 'utf-8');

    // Check for essential configurations
    const checks = [
      { name: 'defineConfig import', pattern: /import.*defineConfig.*from ['"]vite['"]/ },
      { name: 'path aliases', pattern: /alias:/ },
      { name: 'TypeScript target', pattern: /target:.*es2022/ },
      { name: 'build configuration', pattern: /build:/ }
    ];

    for (const check of checks) {
      if (check.pattern.test(content)) {
        this.addResult(`Vite: ${check.name}`, true);
      } else {
        this.addResult(`Vite: ${check.name}`, false, 'Pattern not found');
      }
    }
  }

  private async testPackageJson(): Promise<void> {
    console.log('Testing package.json...');

    const packagePath = path.join(this.basePath, 'package.json');
    
    if (!fs.existsSync(packagePath)) {
      this.addResult('package.json exists', false, 'File not found');
      return;
    }

    try {
      const content = fs.readFileSync(packagePath, 'utf-8');
      const pkg = JSON.parse(content);

      // Check type module
      if (pkg.type === 'module') {
        this.addResult('ES Modules (type: module)', true);
      } else {
        this.addResult('ES Modules (type: module)', false, 'type: module not set');
      }

      // Check scripts
      const requiredScripts = ['dev', 'build', 'typecheck'];
      for (const script of requiredScripts) {
        if (pkg.scripts?.[script]) {
          this.addResult(`Script: ${script}`, true);
        } else {
          this.addResult(`Script: ${script}`, false, 'Script not defined');
        }
      }

      // Check dependencies
      if (pkg.devDependencies?.typescript) {
        this.addResult('TypeScript dependency', true);
      } else {
        this.addResult('TypeScript dependency', false, 'Not found in devDependencies');
      }

      this.addResult('package.json valid', true);
    } catch (error) {
      this.addResult('package.json valid', false, `Parse error: ${(error as Error).message}`);
    }
  }

  private async testCoreFiles(): Promise<void> {
    console.log('Testing Core Architecture Files...');

    const requiredFiles = [
      { path: 'src/core/types.ts', name: 'Type Definitions' },
      { path: 'src/core/api/client.ts', name: 'API Client' },
      { path: 'src/core/state/store.ts', name: 'State Manager' },
      { path: 'src/core/events/bus.ts', name: 'Event Bus' },
      { path: 'src/core/utils/index.ts', name: 'Utilities' },
      { path: 'src/design-system/tokens/colors.ts', name: 'Design Tokens' },
      { path: 'src/main.ts', name: 'Main Entry' },
      { path: 'index.html', name: 'HTML Entry' }
    ];

    for (const file of requiredFiles) {
      const fullPath = path.join(this.basePath, file.path);
      if (fs.existsSync(fullPath)) {
        this.addResult(`File: ${file.name}`, true);
      } else {
        this.addResult(`File: ${file.name}`, false, 'File not found');
      }
    }
  }

  private async testTypeDefinitions(): Promise<void> {
    console.log('Testing Type Definitions...');

    const typesPath = path.join(this.basePath, 'src/core/types.ts');
    
    if (!fs.existsSync(typesPath)) {
      this.addResult('types.ts accessible', false, 'File not found');
      return;
    }

    const content = fs.readFileSync(typesPath, 'utf-8');

    // Check for essential types
    const requiredTypes = [
      'AppState',
      'AppEvent',
      'ChatMessage',
      'Document',
      'SystemStatus'
    ];

    for (const type of requiredTypes) {
      if (content.includes(`export interface ${type}`) || 
          content.includes(`export type ${type}`)) {
        this.addResult(`Type: ${type}`, true);
      } else {
        this.addResult(`Type: ${type}`, false, 'Type not found');
      }
    }
  }

  private async testModuleImports(): Promise<void> {
    console.log('Testing Module Structure...');

    // Test API client imports
    const apiPath = path.join(this.basePath, 'src/core/api/client.ts');
    if (fs.existsSync(apiPath)) {
      const content = fs.readFileSync(apiPath, 'utf-8');
      
      if (content.includes('../types')) {
        this.addResult('API Client imports types', true);
      } else {
        this.addResult('API Client imports types', false, 'Import not found');
      }
    }

    // Test state store imports
    const storePath = path.join(this.basePath, 'src/core/state/store.ts');
    if (fs.existsSync(storePath)) {
      const content = fs.readFileSync(storePath, 'utf-8');
      
      if (content.includes('../types')) {
        this.addResult('State Store imports types', true);
      } else {
        this.addResult('State Store imports types', false, 'Import not found');
      }
    }

    // Test main.ts imports
    const mainPath = path.join(this.basePath, 'src/main.ts');
    if (fs.existsSync(mainPath)) {
      const content = fs.readFileSync(mainPath, 'utf-8');
      
      const requiredImports = [
        './core/api/client',
        './core/state/store',
        './core/events/bus',
        './design-system/tokens/colors'
      ];

      for (const imp of requiredImports) {
        if (content.includes(imp)) {
          this.addResult(`Import: ${imp}`, true);
        } else {
          this.addResult(`Import: ${imp}`, false, 'Import not found');
        }
      }
    }
  }

  private printResults(): void {
    console.log();
    console.log('='.repeat(70));
    console.log('VALIDATION RESULTS');
    console.log('='.repeat(70));
    console.log();

    const passed = this.results.filter(r => r.passed).length;
    const failed = this.results.filter(r => !r.passed).length;
    const total = this.results.length;

    for (const result of this.results) {
      const status = result.passed ? '[PASS]' : '[FAIL]';
      const color = result.passed ? '\x1b[32m' : '\x1b[31m';
      const reset = '\x1b[0m';
      
      console.log(`${color}${status}${reset} ${result.name}`);
      if (result.error) {
        console.log(`       → ${result.error}`);
      }
    }

    console.log();
    console.log('-'.repeat(70));
    console.log(`Total: ${total} tests`);
    console.log(`Passed: ${passed} (${((passed/total)*100).toFixed(1)}%)`);
    console.log(`Failed: ${failed}`);
    console.log('-'.repeat(70));
    console.log();

    if (failed === 0) {
      console.log('\x1b[32m✓ PHASE 1 VALIDATION COMPLETE - ALL TESTS PASSED\x1b[0m');
      console.log();
      console.log('Next: Run TypeScript compilation check');
      console.log('  npm install');
      console.log('  npm run typecheck');
      console.log();
    } else {
      console.log('\x1b[31m✗ PHASE 1 VALIDATION FAILED - FIX ERRORS BEFORE PROCEEDING\x1b[0m');
      process.exit(1);
    }
  }
}

// Run validation
const validator = new Phase1Validator('./frontend-v2');
validator.runAllTests().catch(console.error);
