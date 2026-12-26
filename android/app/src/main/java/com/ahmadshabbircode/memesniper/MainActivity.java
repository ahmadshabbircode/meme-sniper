package com.ahmadshabbircode.memesniper;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.JavascriptInterface;
import android.content.SharedPreferences;
import android.preference.PreferenceManager;
import android.graphics.Color;

public class MainActivity extends Activity {

    WebView w;
    SharedPreferences p;

    @Override
    public void onCreate(Bundle b) {
        super.onCreate(b);

        p = PreferenceManager.getDefaultSharedPreferences(this);
        w = new WebView(this);

        w.setBackgroundColor(Color.rgb(10, 15, 26));
        w.getSettings().setJavaScriptEnabled(true);
        w.getSettings().setDomStorageEnabled(true);
        w.setWebViewClient(new WebViewClient());

        w.addJavascriptInterface(new Object() {

            @JavascriptInterface
            public String url() {
                return p.getString("url", "");
            }

            @JavascriptInterface
            public String key() {
                return p.getString("key", "");
            }

            @JavascriptInterface
            public void save(String u, String k) {
                p.edit()
                    .putString("url", u)
                    .putString("key", k)
                    .apply();
            }

        }, "Bridge");

        setContentView(w);
        w.loadDataWithBaseURL(null, page(), "text/html", "UTF-8", null);
    }

    String page() {

        return """
        <!doctype html>
        <html>
        <head>
        <meta name=viewport content='width=device-width,initial-scale=1'>

        <style>
        body{
            background:#0a0f1a;
            color:white;
            font:15px Arial;
            padding:16px
        }

        .card{
            background:#151e30;
            border:1px solid #30415e;
            border-radius:14px;
            padding:14px;
            margin:12px 0
        }

        h2{color:#7dd3fc}

        input{
            width:96%;
            padding:12px;
            margin:5px 0;
            background:#080e19;
            color:white;
            border:1px solid #52627c;
            border-radius:8px
        }

        button{
            padding:13px;
            border:0;
            border-radius:9px;
            margin:4px;
            font-weight:bold
        }

        .go{background:#16a34a;color:white}
        .stop{background:#dc2626;color:white}
        .blue{background:#2563eb;color:white}

        pre{
            white-space:pre-wrap;
            overflow-wrap:anywhere
        }
        </style>
        </head>

        <body>

        <h2>MEME SNIPER</h2>
        <p>Manual scanner control • Paper-first</p>

        <div class=card>
            <b>Backend settings</b>

            <input id=u placeholder='https://your-render-service.onrender.com'>
            <input id=k type=password placeholder='API key'>

            <button class=blue onclick=save()>SAVE</button>
        </div>

        <div class=card>
            <b>Scanner</b>

            <p id=s>Not connected</p>

            <button class=go onclick="api('/api/start','POST')">START</button>
            <button class=stop onclick="api('/api/stop','POST')">STOP</button>
            <button class=blue onclick="api('/api/status','GET')">REFRESH</button>
        </div>

        <div class=card>
            <b>Trading mode</b>

            <p>Paper trading is the default. Live trading is disabled by the backend.</p>

            <button class=go onclick="mode('paper')">PAPER ON</button>
            <button class=stop onclick=live()>ENABLE LIVE</button>
        </div>

        <div class=card>
            <b>Status / logs</b>
            <pre id=l>No data</pre>
        </div>

        <script>

        const u = document.getElementById('u');
        const k = document.getElementById('k');
        const s = document.getElementById('s');
        const l = document.getElementById('l');

        u.value = Bridge.url();
        k.value = Bridge.key();

        function baseUrl(){
            return u.value.endsWith('/')
                ? u.value.slice(0, -1)
                : u.value;
        }

        function save(){

            if(!u.value.startsWith('https://') || !k.value){
                alert('Enter HTTPS URL and API key');
                return;
            }

            Bridge.save(baseUrl(), k.value);
            alert('Saved successfully');
        }

        async function api(path, m){

            try{

                let r = await fetch(baseUrl() + path, {
                    method: m,
                    headers: {
                        'X-API-Key': k.value
                    }
                });

                let d = await r.json();

                s.innerText = 'HTTP ' + r.status + ' | ' +
                    (d.running ? 'RUNNING' : 'STOPPED');

                l.innerText = JSON.stringify(d, null, 2);

                if(!r.ok){
                    alert(d.detail || 'Request failed');
                }

            }catch(e){

                s.innerText = 'Connection error';
                l.innerText = e.toString();

            }
        }

        // Automatic backend status refresh every 5 minutes
setInterval(() => {
    if (u.value.trim() && k.value.trim()) {
        api('/api/status', 'GET');
    }
}, 5 * 60 * 1000);

        function mode(m){

            fetch(baseUrl() + '/api/mode', {
                method: 'POST',

                headers: {
                    'Content-Type': 'application/json',
                    'X-API-Key': k.value
                },

                body: JSON.stringify({
                    mode: m
                })

            })
            .then(r => r.json())
            .then(d => {

                l.innerText = JSON.stringify(d, null, 2);
                alert(d.detail || 'Paper mode selected');

            })
            .catch(e => {
                l.innerText = e.toString();
            });
        }

        function live(){

            alert('Real trading is currently disabled for safety.');

        }

        </script>

        </body>
        </html>
        """;
    }
}
