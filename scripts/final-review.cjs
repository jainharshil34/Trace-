const {chromium}=require('../frontend/node_modules/playwright');
const fs=require('fs'); const path=require('path');
(async()=>{const root=path.resolve(__dirname,'..');const out=path.join(root,'output/review');fs.mkdirSync(out,{recursive:true});const browser=await chromium.launch({headless:true});const page=await browser.newPage();const results=[];
for(const [width,height] of (process.env.TRACE_PDF_ONLY ? [] : [[1366,768],[1440,900],[1920,1080],[390,844]])){
 await page.setViewportSize({width,height});
 for(const route of ['overview','network','agents','investigations','evidence','trust','history','simulations','settings','docs']){
  await page.goto('http://127.0.0.1:5173/'+route);await page.locator('h1').waitFor();
  const state=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth+2).slice(0,6).map(e=>({tag:e.tagName,cls:e.className}))}));results.push({width,height,route,...state});
 }
 await page.screenshot({path:path.join(out,`viewport-${width}.png`),fullPage:true});
}
if(results.length)fs.writeFileSync(path.join(out,'viewports.json'),JSON.stringify(results,null,2));
const html=fs.readFileSync(path.join(out,'submission.html'),'utf8');await page.setContent(html);await page.pdf({path:path.join(root,'output/TRACE_SUBMISSION.pdf'),format:'A4',printBackground:true,preferCSSPageSize:true});await page.screenshot({path:path.join(out,'submission-preview.png'),fullPage:true});await browser.close();})();
