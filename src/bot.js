const express = require('express');
const puppeteer = require('puppeteer');
const app = express();

app.use(express.json());

let browser;

(async () => {
    try {
        browser = await puppeteer.launch({
            args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
        });
        console.log('Browser runtime initialized.');
    } catch (err) {
        console.error('Failed to launch browser:', err);
    }
})();

app.post('/visit', async (req, res) => {
    const targetUrl = req.body.url;
    res.send('Request accepted!'); 

    if (!browser) {
        console.error("Browser instance is not ready.");
        return;
    }

    let page;
    try {
        page = await browser.newPage();
        
        await page.setCookie({
            name: 'kuki',
            value: 'PETIR{tanknight_stop_forcing_me_to_make_challs}',
            domain: 'web', 
            httpOnly: false,
            secure: false
        });

        await page.goto(targetUrl, { waitUntil: 'networkidle2', timeout: 5000 });
        await new Promise(r => setTimeout(r, 2000)); 
    } catch (error) {
        console.error("Bot Execution Error:", error.message);
    } finally {
        if (page) {
            await page.close();
        }
    }
});

app.listen(3000, () => console.log('Bot port 3000'));