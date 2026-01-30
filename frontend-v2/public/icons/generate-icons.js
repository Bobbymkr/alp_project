/**
 * Icon Generator Script
 * Generates PNG icons from SVG for PWA
 * Run with: node generate-icons.js
 */

const fs = require('fs');
const path = require('path');

// Check if running in Node.js environment with canvas support
let Canvas;
try {
  Canvas = require('canvas');
} catch (e) {
  console.log('Canvas not available. Using placeholder generation...');
}

const sizes = [72, 96, 128, 192, 512];
const outputDir = path.join(__dirname, 'icons');

async function generateIcons() {
  console.log('Generating PWA icons...');
  
  // Ensure output directory exists
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }
  
  if (!Canvas) {
    // Generate placeholder instructions
    generatePlaceholderInstructions();
    return;
  }
  
  // Read SVG source
  const svgPath = path.join(outputDir, 'icon.svg');
  if (!fs.existsSync(svgPath)) {
    console.error('SVG icon not found:', svgPath);
    return;
  }
  
  const svgContent = fs.readFileSync(svgPath, 'utf-8');
  
  for (const size of sizes) {
    try {
      const canvas = Canvas.createCanvas(size, size);
      const ctx = canvas.getContext('2d');
      
      // Parse SVG and render
      const img = new Canvas.Image();
      img.src = Buffer.from(svgContent);
      
      ctx.drawImage(img, 0, 0, size, size);
      
      // Save PNG
      const buffer = canvas.toBuffer('image/png');
      const outputPath = path.join(outputDir, `icon-${size}x${size}.png`);
      fs.writeFileSync(outputPath, buffer);
      
      console.log(`✓ Generated ${size}x${size} icon`);
    } catch (error) {
      console.error(`✗ Failed to generate ${size}x${size} icon:`, error.message);
    }
  }
  
  // Also generate maskable icons (with padding for safe zone)
  await generateMaskableIcons(svgContent);
  
  console.log('\nIcon generation complete!');
  console.log('Icons saved to:', outputDir);
}

async function generateMaskableIcons(svgContent) {
  if (!Canvas) return;
  
  const maskableSizes = [192, 512];
  
  for (const size of maskableSizes) {
    try {
      const canvas = Canvas.createCanvas(size, size);
      const ctx = canvas.getContext('2d');
      
      // Fill background
      const gradient = ctx.createLinearGradient(0, 0, size, size);
      gradient.addColorStop(0, '#2563eb');
      gradient.addColorStop(1, '#1d4ed8');
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, size, size);
      
      // Draw icon with padding (10% safe zone for maskable)
      const padding = size * 0.1;
      const iconSize = size - (padding * 2);
      
      const img = new Canvas.Image();
      img.src = Buffer.from(svgContent);
      
      ctx.drawImage(img, padding, padding, iconSize, iconSize);
      
      // Save PNG
      const buffer = canvas.toBuffer('image/png');
      const outputPath = path.join(outputDir, `icon-maskable-${size}x${size}.png`);
      fs.writeFileSync(outputPath, buffer);
      
      console.log(`✓ Generated maskable ${size}x${size} icon`);
    } catch (error) {
      console.error(`✗ Failed to generate maskable ${size}x${size} icon:`, error.message);
    }
  }
}

function generatePlaceholderInstructions() {
  const instructions = `
# Icon Generation Instructions

Since canvas is not available in this environment, please manually generate the icons:

1. Use the SVG file at: public/icons/icon.svg
2. Convert to PNG at these sizes:
   - 72x72 (favicon and badge)
   - 96x96 (shortcut icons)
   - 128x128 (general purpose)
   - 192x192 (PWA icon)
   - 512x512 (splash screen)

## Online Tools:
- https://cloudconvert.com/svg-to-png
- https://convertio.co/svg-png/
- Figma or Sketch export

## File naming:
- icon-72x72.png
- icon-96x96.png
- icon-128x128.png
- icon-192x192.png
- icon-512x512.png
- icon-maskable-192x192.png
- icon-maskable-512x512.png

Place all generated files in: public/icons/
`;

  const readmePath = path.join(outputDir, 'README.md');
  fs.writeFileSync(readmePath, instructions);
  console.log('Generated icon generation instructions at:', readmePath);
}

// Run if called directly
if (require.main === module) {
  generateIcons().catch(console.error);
}

module.exports = { generateIcons };
