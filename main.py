import os
import json
import subprocess
import random
import asyncio
import time
from pathlib import Path
import requests

# ==========================================
# 1. SETUP
# ==========================================
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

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
# 2. THE MULTI-AGENT CHAIN (GROQ)
# ==========================================
def call_groq_agent(system_prompt, user_prompt, api_key, is_json=False):
    """Helper to talk to the Groq (Llama 3) API"""
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    
    payload = {
        "model": "llama3-70b-8192",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7
    }
    if is_json:
        payload["response_format"] = {"type": "json_object"}

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=20)
        res.raise_for_status()
        return res.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"Agent API Error: {e}")
        return None

def get_script(api_key):
    fallback = random.choice(TOPICS)
    
    if not api_key:
        print("No GROQ_API_KEY provided. Using fallback script.")
        return fallback

    print("🤖 Starting Agent Chain...")
    
    # --- AGENT 1: THE STRATEGIST ---
    topic = random.choice(["BMI Calculator", "EMI Calculator", "Percentage Calculator"])
    strategist_system = "You are a genius ad strategist. You find the emotional 'purpose' behind boring math tools. Keep your response under 3 sentences."
    strategist_user = f"Create a strategy for a 10-second Instagram Reel ad for the {topic} on HumpyCalculator.com. How do we make the user feel relieved or empowered?"
    
    strategy = call_groq_agent(strategist_system, strategist_user, api_key)
    if not strategy:
        print("Strategist failed. Using fallback.")
        return fallback
        
    print(f"🧠 Strategist Agent: {strategy}")

    # --- AGENT 2: THE COPYWRITER ---
    copywriter_system = """You are an expert ad copywriter. You output ONLY valid JSON. 
    The JSON must have these keys exactly: "hook" (max 5 words, text on screen), "calc" (the calculator name), "input1" (a realistic number), "input2" (a realistic number), "result" (the calculated answer)."""
    
    copywriter_user = f"Using this strategy: '{strategy}', write the JSON for the {topic} video ad."
    
    json_script = call_groq_agent(copywriter_system, copywriter_user, api_key, is_json=True)
    
    if json_script:
        try:
            final_script = json.loads(json_script)
            print(f"✍️ Copywriter Agent: {final_script}")
            return final_script
        except Exception as e:
            print(f"Agent JSON Parsing Error: {e}")
            return fallback
    else:
        print("Copywriter failed. Using fallback.")
        return fallback

# ==========================================
# 3. VOICE GENERATOR
# ==========================================
async def generate_voice(text, output_path):
    try:
        import edge_tts
        communicate = edge_tts.Communicate(text, "en-US-AriaNeural", rate="+15%")
        await communicate.save(str(output_path))
    except Exception as e:
        print(f"TTS Error: {e}. Creating silent audio.")
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "12", str(output_path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# ==========================================
# 4. HTML VIDEO TEMPLATE (Fast Rendering)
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
            
            /* Fast Glow */
            .glow {{ position: absolute; width: 1200px; height: 1200px; background: radial-gradient(circle, rgba(122,28,46,0.5) 0%, transparent 60%); }}
            
            /* Hook Text */
            .hook {{ position: absolute; top: 15%; width: 100%; text-align: center; font-size: 85px; font-weight: 900; color: #fff; line-height: 1.2; padding: 0 50px; text-shadow: 0 10px 30px rgba(0,0,0,0.5); opacity: 0; transform: translateY(30px); }}
            
            /* Phone Mockup */
            .phone {{ 
                position: relative; width: 480px; height: 960px; background: #000; border-radius: 60px; 
                border: 16px solid #333; box-shadow: 0 40px 100px rgba(0,0,0,0.8), 0 0 0 4px #555;
                opacity: 0; transform: scale(0.8) translateY(100px); z-index: 10;
            }}
            .screen {{ width: 100%; height: 100%; background: {THEME['bg']}; border-radius: 44px; overflow: hidden; position: relative; }}
            
            /* Browser Bar */
            .browser {{ height: 65px; background: #fff; display: flex; align-items: center; padding: 0 20px; border-bottom: 1px solid #ddd; }}
            .url {{ flex: 1; height: 40px; background: #eee; border-radius: 20px; font-size: 18px; display: flex; align-items: center; padding-left: 20px; color: #333; font-weight: 600; }}
            
            /* Website Content */
            .web {{ padding: 30px; display: flex; flex-direction: column; gap: 20px; }}
            .web h1 {{ font-size: 32px; color: {THEME['primary']}; text-align: center; font-weight: 800; line-height: 1.2; }}
            
            .calc-card {{ background: #fff; padding: 30px; border-radius: 24px; box-shadow: 0 10px 20px rgba(0,0,0,0.05); margin-top: 20px; }}
            .calc-title {{ font-weight: 800; color: {THEME['text']}; margin-bottom: 20px; font-size: 24px; }}
            
            .input-group {{ margin-bottom: 20px; }}
            .input-group label {{ display: block; font-size: 14px; color: #666; margin-bottom: 8px; font-weight: 600; }}
            .input-box {{ width: 100%; height: 60px; background: #f8fafc; border: 3px solid #e2e8f0; border-radius: 12px; display: flex; align-items: center; padding: 0 20px; font-size: 28px; font-weight: 800; color: {THEME['text']}; }}
            
            .btn {{ width: 100%; height: 70px; background: {THEME['primary']}; color: #fff; border-radius: 14px; display: flex; align-items: center; justify-content: center; font-size: 26px; font-weight: 800; margin-top: 20px; box-shadow: 0 10px 20px rgba(122,28,46,0.3); }}
            
            /* Result Popup */
            .result-pop {{ position: absolute; bottom: 60px; left: 30px; right: 30px; background: #fff; border-radius: 24px; padding: 40px; box-shadow: 0 20px 40px rgba(0,0,0,0.2); text-align: center; opacity: 0; transform: translateY(50px); border: 3px solid {THEME['accent']}; }}
            .result-pop h2 {{ color: {THEME['accent']}; font-size: 18px; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 10px; }}
            .result-pop .number {{ font-size: 65px; font-weight: 900; color: {THEME['text']}; }}
            
            /* CTA Scene */
            .cta {{ position: absolute; inset: 0; background: {THEME['primary']}; display: flex; flex-direction: column; align-items: center; justify-content: center; opacity: 0; z-index: 20; }}
            .cta h2 {{ color: #fff; font-size: 70px; font-weight: 900; margin-bottom: 30px; }}
            .cta .btn-cta {{ background: #fff; color: {THEME['primary']}; padding: 25px 50px; border-radius: 50px; font-size: 36px; font-weight: 800; }}
            .cta p {{ color: rgba(255,255,255,0.8); margin-top: 30px; font-size: 28px; }}
            
            /* Cursor */
            .cursor {{ position: absolute; width: 50px; height: 50px; background: rgba(0,0,0,0.5); border: 3px solid white; border-radius: 50%; opacity: 0; z-index: 100; transform: translate(-50%, -50%); }}
        </style>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.2/gsap.min.js"></script>
    </head>
    <body>
        <div id="canvas">
            <div class="glow"></div>
            <div class="hook">{script.get('hook', 'Stop calculating by hand.')}</div>
            
            <div class="phone" id="phone">
                <div class="screen">
                    <div class="browser"><div class="url">humpycalculator.com</div></div>
                    <div class="web">
                        <h1>Compute Anything.<br>Understand Everything.</h1>
                        <div class="calc-card">
                            <div class="calc-title">{script.get('calc', 'Calculator')}</div>
                            <div class="input-group"><label>Value 1</label><div class="input-box" id="in1"></div></div>
                            <div class="input-group"><label>Value 2</label><div class="input-box" id="in2"></div></div>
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
            tl.to(".hook", {{ duration: 0.5, opacity: 1, y: 0, ease: "power3.out" }}, 0.5);
            tl.to(".hook", {{ duration: 0.5, opacity: 0, y: -30, ease: "power3.in" }}, 2.5);
            tl.to(".phone", {{ duration: 0.8, opacity: 1, scale: 1, y: 0, ease: "back.out(1.5)" }}, 2.0);
            tl.to(".cursor", {{ duration: 0.5, opacity: 1, left: "350px", top: "650px" }}, 3.5);
            
            tl.call(() => {{
                const el = document.getElementById('in1');
                let text = "{script.get('input1', '10')}";
                let i = 0;
                let int = setInterval(() => {{ el.innerText = text.slice(0, i); i++; if(i > text.length) clearInterval(int); }}, 80);
            }}, null, 4.0);
            
            tl.call(() => {{
                const el = document.getElementById('in2');
                let text = "{script.get('input2', '20')}";
                let i = 0;
                let int = setInterval(() => {{ el.innerText = text.slice(0, i); i++; if(i > text.length) clearInterval(int); }}, 80);
            }}, null, 4.8);
            
            tl.to(".cursor", {{ duration: 0.3, left: "270px", top: "850px" }}, 6.2);
            tl.to("#btn", {{ duration: 0.1, scale: 0.95 }}, 6.5);
            tl.to("#btn", {{ duration: 0.1, scale: 1 }}, 6.7);
            tl.to("#resultPop", {{ duration: 0.5, opacity: 1, y: 0, ease: "back.out(2)" }}, 6.8);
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
    print("Rendering video frames directly to memory (this is much faster)...")
    
    html_file = "temp.html"
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)
        
    from playwright.sync_api import sync_playwright
    
    frames = 12 * 30 # 12 seconds at 30fps
    
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", "30", "-i", "-",
        "-i", str(audio_file), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(output_file)
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu"])
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        page.goto(f"file://{os.path.abspath(html_file)}")
        page.wait_for_timeout(500)
        
        start_time = time.time()
        for f in range(frames):
            page.evaluate(f"gsap.globalTimeline.time({f / 30})")
            frame_bytes = page.screenshot(type="jpeg", quality=90)
            ff.stdin.write(frame_bytes)
            
            if f % 60 == 0:
                print(f"Rendered frame {f}/{frames} ({(time.time() - start_time):.1f}s)")
            
        browser.close()
        
    ff.stdin.close()
    ff.wait()
    
    os.remove(html_file)
    print(f"Video rendered successfully in {(time.time() - start_time)/60:.1f} minutes!")

def main():
    print("Starting Ad Generator...")
    
    # Look for the new GROQ API Key
    api_key = os.environ.get("GROQ_API_KEY")
    
    script = get_script(api_key)
    print(f"Final Script: {script}")
    
    full_text = f"{script.get('hook', '')} Try Humpy Calculator."
    audio_file = "voice.mp3"
    asyncio.run(generate_voice(full_text, audio_file))
    
    html = build_html(script)
    output_video = "final_ad.mp4"
    render_video(html, output_video, audio_file)
    
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    
    if bot_token and chat_id:
        print("Sending to Telegram...")
        url = f"https://api.telegram.org/bot{bot_token}/sendVideo"
        subprocess.run([
            "curl", "-s", "-X", "POST", url,
            "-F", f"chat_id={chat_id}",
            "-F", "caption=Here is your new purpose-driven agent ad!",
            "-F", f"video=@{output_video}"
        ])
        print("Sent!")

if __name__ == "__main__":
    main()
