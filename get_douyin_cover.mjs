import { chromium } from 'playwright';
import fs from 'fs';

const CHROME_CDP = 'http://127.0.0.1:9222';
const VIDEO_URL = 'https://www.douyin.com/video/7612277224019938570';

async function main() {
  console.log('Connecting to Chrome...');
  const browser = await chromium.connectOverCDP(CHROME_CDP);
  const ctx = browser.contexts()[0];
  const page = await ctx.newPage();
  
  console.log('Navigating to video page...');
  await page.goto(VIDEO_URL, { waitUntil: 'domcontentloaded', timeout: 15000 });
  await page.waitForTimeout(3000);
  
  // Take screenshot to see what's visible
  await page.screenshot({ path: 'D:\\douyin\\orchestrator\\douyin_video_page.png', fullPage: false });
  console.log('Screenshot saved');
  
  // Try to find og:image meta tag
  const ogImage = await page.$eval('meta[property="og:image"]', el => el.content).catch(() => null);
  if (ogImage) {
    console.log('OG Image:', ogImage);
  } else {
    // Try to find any image in the page
    const images = await page.$$eval('img', imgs => imgs.map(img => ({src: img.src, alt: img.alt})).slice(0, 10));
    console.log('Page images:', JSON.stringify(images, null, 2));
  }
  
  // Get page title and URL
  console.log('Title:', await page.title());
  console.log('URL:', page.url());
  
  await browser.close();
}

main().then(() => process.exit(0)).catch(e => { console.error(e.message); process.exit(1); });
