import os
import json
import subprocess
import random
import asyncio
import shutil
import time
from pathlib import Path
import requests

# ==========================================
# 1. SETUP
# ==========================================
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

# Theme colors from humpycalculator.com
THEME = {
    "primary": "#7A1C2E",
    "bg": "#FCE8ED",
    "text": "#111827",
    "accent": "#059669",
    "dark": "#0F172A"
}

TOPICS = [
    {"hook": "Stop calculating by hand.", "calc": "BMI Calculator", "input1": "70", "input2": "1.75", "result": "22.9"},
    {"hook": "Need to split a bill fast?", "calc": "Percentage Calculator", "input1": "2500", "input2": "15", "result": "375"},
    {"hook": "Don't guess your loan EMI.", "calc": "EMI Calculator", "input1": "500000", "input2": "8.5", "result": "10,138"},
    {"hook": "Confused by compound interest?", "calc": "Compound Interest", "input1": "10000", "input2": "5", "result": "16,453"}
]

# ==========================================
# 2. AI SCRIPT GENERATOR (WITH FALLBACK)
# ==========================================
def get_script(api_key):
    # If no key, or API fails, use this fallback so the video ALWAYS renders
    fallback = random.choice(TOPICS)
    
    if not api_key:
        print("No API key provided. Using fallback script.")
        return fallback

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
    prompt = "Write a short 3-scene ad script for Humpy Calculator. Output ONLY JSON with keys: hook (max 5 words), calc (name of calculator), input1 (a number), input2 (a number), result (the answer)."
    
    try:
        res = requests.post(
            url, headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}},
            timeout=10
        )
        res.raise_for_status()
        data = json.loads(res.json()["candidates"][0]["content"]["parts"][0]["text"])
        print("Successfully generated AI script!")
        return data
    except Exception as e:
        print(f"API Error ({e}). Falling back to pre-written script.")
        return fallback

# ==========================================
# 3. VOICE GENERATOR
# ==========================================
async def generate_voice(text, output_path):
    try:
        import edge_tts
        # Using a fast, energetic voice for the ad
        communicate = edge_tts.Communicate(text, "en-US-AriaNeural", rate="+15%")
        await communicate.save(str(output_path))
    except Exception as e:
        print(f"TTS Error: {e}. Creating silent audio.")
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "12", str(output_path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# ==========================================
# 4. HTML VIDEO TEMPLATE (The Relatable Phone Mockup)
# ==========================================
def build_html(script):
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800;900&display=swap');
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }}
            body {{ width: 1080px; height: 1920px; overflow: hidden; background: {THEME['dark']}; }}
            
            #canvas {{ width: 100%; height: 100%; position: relative; display: flex; align-items: center; justify-content: center; }}
            
            /* Glowing background */
            .glow {{ position: absolute; width: 800px; height: 800px; background: {THEME['primary']}; filter: blur(150px); opacity: 0.4; border-radius: 50%; }}
            
            /* Hook Text */
            .hook {{ position: absolute; top: 15%; width: 100%; text-align: center; font-size: 80px; font-weight: 900; color: #fff; line-height: 1.2; padding: 0 50px; text-shadow: 0 10px 30px rgba(0,0,0,0.5); opacity: 0; transform: translateY(30px); }}
            
            /* Phone Mockup */
            .phone {{ 
                position: relative; width: 450px; height: 900px; background: #000; border-radius: 60px; 
                border: 16px solid #333; box-shadow: 0 40px 100px rgba(0,0,0,0.8), 0 0 0 4px #555;
                opacity: 0; transform: scale(0.8) translateY(100px); z-index: 10;
            }}
            .screen {{ width: 100%; height: 100%; background: {THEME['bg']}; border-radius: 44px; overflow: hidden; position: relative; }}
            
            /* Browser Bar */
            .browser {{ height: 60px; background: #fff; display: flex; align-items: center; padding: 0 20px; border-bottom: 1px solid #ddd; }}
            .url {{ flex: 1; height: 35px; background: #eee; border-radius: 20px; font-size: 16px; display: flex; align-items: center; padding-left: 20px; color: #333; font-weight: 600; }}
            
            /* Website Content */
            .web {{ padding: 30px; display: flex; flex-direction: column; gap: 20px; }}
            .web h1 {{ font-size: 28px; color: {THEME['primary']}; text-align: center; font-weight: 800; }}
            .web p {{ text-align: center; color: #666; font-size: 14px; }}
            
            .calc-card {{ background: #fff; padding: 20px; border-radius: 20px; box-shadow: 0 10px 20px rgba(0,0,0,0.05); margin-top: 20px; }}
            .calc-title {{ font-weight: 800; color: {THEME['text']}; margin-bottom: 20px; font-size: 20px; }}
            
            .input-group {{ margin-bottom: 15px; }}
            .input-group label {{ display: block; font-size: 12px; color: #666; margin-bottom: 5px; font-weight: 600; }}
            .input-box {{ width: 100%; height: 50px; background: #f8fafc; border: 2px solid #e2e8f0; border-radius: 10px; display: flex; align-items: center; padding: 0 15px; font-size: 20px; font-weight: 800; color: {THEME['text']}; }}
            
            .btn {{ width: 100%; height: 60px; background: {THEME['primary']}; color: #fff; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800; margin-top: 20px; box-shadow: 0 10px 20px rgba(122,28,46,0.3); }}
            
            /* Result Popup */
            .result-pop {{ position: absolute; bottom: 50px; left: 20px; right: 20px; background: #fff; border-radius: 20px; padding: 30px; box-shadow: 0 20px 40px rgba(0,0,0,0.2); text-align: center; opacity: 0; transform: translateY(50px); border: 2px solid {THEME['accent']}; }}
            .result-pop h2 {{ color: {THEME['accent']}; font-size: 14px; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 10px; }}
            .result-pop .number {{ font-size: 50px; font-weight: 900; color: {THEME['text']}; }}
            
            /* CTA Scene */
            .cta {{ position: absolute; inset: 0; background: {THEME['primary']}; display: flex; flex-direction: column; align-items: center; justify-content: center; opacity: 0; z-index: 20; }}
            .cta h2 {{ color: #fff; font-size: 60px; font-weight: 900; margin-bottom: 20px; }}
            .cta .btn-cta {{ background: #fff; color: {THEME['primary']}; padding: 20px 40px; border-radius: 50px; font-size: 30px; font-weight: 800; }}
            .cta p {{ color: rgba(255,255,255,0.8); margin-top: 20px; font-size: 24px; }}
            
            /* Cursor */
            .cursor {{ position: absolute; width: 40px; height: 40px; background: rgba(0,0,0,0.5); border: 2px solid white; border-radius: 50%; opacity: 0; z-index: 100; transform: translate(-50%, -50%); }}
        </style>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.2/gsap.min.js"></script>
    </head>
    <body>
        <div id="canvas">
            <div class="glow"></div>
            
            <div class="hook">{script.get('hook', 'Stop calculating by hand.')}</div>
            
            <div class="phone" id="phone">
                <div class="screen">
                    <div class="browser">
                        <div class="url">humpycalculator.com</div>
                    </div>
                    <div class="web">
                        <h1>Compute Anything.<br>Understand Everything.</h1>
                        <div class="calc-card">
                            <div class="calc-title">{script.get('calc', 'Calculator')}</div>
                            <div class="input-group">
                                <label>Value 1</label>
                                <div class="input-box" id="in1"></div>
                            </div>
                            <div class="input-group">
                                <label>Value 2</label>
                                <div class="input-box" id="in2"></div>
                            </div>
                            <div class="btn" id="btn">Calculate</div>
                        </div>
                    </div>
                    
                    <div class="result-pop" id="resultPop">
                        <h2>Calculated Result</h2>
                        <div class="number" id="resNum">{script.get('result', '0')}</div>
                    </div>
                </div>
            </div>
            
            <div class="cursor" id="cursor"></div>
            
            <div class="cta" id="cta">
                <h2>Try it free</h2>
                <div class="btn-cta">humpycalculator.com</div>
                <p>Link in bio</p>
            </div>
        </div>

        <script>
            const tl = gsap.timeline();
            
            // Scene 1: Hook
            tl.to(".hook", {{ duration: 0.5, opacity: 1, y: 0, ease: "power3.out" }}, 0.5);
            tl.to(".hook", {{ duration: 0.5, opacity: 0, y: -30, ease: "power3.in" }}, 2.5);
            
            // Scene 2: Phone appears
            tl.to(".phone", {{ duration: 0.8, opacity: 1, scale: 1, y: 0, ease: "back.out(1.5)" }}, 2.0);
            
            // Scene 3: Typing & Cursor
            tl.to(".cursor", {{ duration: 0.5, opacity: 1, left: "300px", top: "600px" }}, 3.5);
            
            // Type Input 1
            tl.call(() => {{
                const el = document.getElementById('in1');
                let text = "{script.get('input1', '10')}";
                let i = 0;
                let int = setInterval(() => {{
                    el.innerText = text.slice(0, i);
                    i++;
                    if(i > text.length) clearInterval(int);
                }}, 100);
            }}, null, 4.0);
            
            // Type Input 2
            tl.call(() => {{
                const el = document.getElementById('in2');
                let text = "{script.get('input2', '20')}";
                let i = 0;
                let int = setInterval(() => {{
                    el.innerText = text.slice(0, i);
                    i++;
                    if(i > text.length) clearInterval(int);
                }}, 100);
            }}, null, 5.0);
            
            // Click Button
            tl.to(".cursor", {{ duration: 0.3, left: "270px", top: "800px" }}, 6.2);
            tl.to("#btn", {{ duration: 0.1, scale: 0.95 }}, 6.5);
            tl.to("#btn", {{ duration: 0.1, scale: 1 }}, 6.7);
            
            // Show Result
            tl.to("#resultPop", {{ duration: 0.5, opacity: 1, y: 0, ease: "back.out(2)" }}, 6.8);
            
            // Scene 4: CTA
            tl.to(".phone", {{ duration: 0.5, scale: 0.9, opacity: 0 }}, 9.0);
            tl.to("#cta", {{ duration: 0.5, opacity: 1 }}, 9.2);
            tl.from("#cta h2", {{ duration: 0.5, y: 30, opacity: 0 }}, 9.5);
            tl.from(".btn-cta", {{ duration: 0.5, scale: 0, ease: "back.out(2)" }}, 9.8);
        </script>
    </body>
    </html>
    """
    return html

# ==========================================
# 5. MAIN RENDER & EXECUTION
# ==========================================
def render_video(html, output_file, audio_file):
    print("Rendering video frames...")
    
    # Save HTML
    html_file = "temp.html"
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)
        
    # Render using Playwright and FFmpeg
    from playwright.sync_api import sync_playwright
    
    frames = 12 * 30 # 12 seconds at 30fps
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", "30", "-i", "-",
        "-i", str(audio_file), "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(output_file)
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        page.goto(f"file://{os.path.abspath(html_file)}")
        page.wait_for_timeout(500)
        
        for f in range(frames):
            page.evaluate(f"gsap.globalTimeline.time({f / 30})")
            page.screenshot(path="frame.jpg", type="jpeg", quality=90)
            ff.stdin.write(open("frame.jpg", "rb").read())
            
        browser.close()
        
    ff.stdin.close()
    ff.wait()
    
    # Cleanup
    os.remove(html_file)
    os.remove("frame.jpg")
    print("Video rendered successfully!")

def main():
    print("Starting Ad Generator...")
    api_key = os.environ.get("GEMINI_API_KEY")
    
    # 1. Get Script (Uses AI if available, otherwise pre-written fallback)
    script = get_script(api_key)
    print(f"Script used: {script}")
    
    # 2. Generate Voice
    full_text = f"{script['hook']} Try Humpy Calculator."
    audio_file = "voice.mp3"
    asyncio.run(generate_voice(full_text, audio_file))
    
    # 3. Build HTML & Render
    html = build_html(script)
    output_video = "final_ad.mp4"
    render_video(html, output_video, audio_file)
    
    # 4. Send to Telegram
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    
    if bot_token and chat_id:
        print("Sending to Telegram...")
        url = f"https://api.telegram.org/bot{bot_token}/sendVideo"
        subprocess.run([
            "curl", "-s", "-X", "POST", url,
            "-F", f"chat_id={chat_id}",
            "-F", "caption=Here is your new mockup ad!",
            "-F", f"video=@{output_video}"
        ])
        print("Sent!")

if __name__ == "__main__":
    main()
