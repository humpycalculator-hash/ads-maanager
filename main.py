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

# Calculators drawn from your website
TOPICS = [
    {"hook": "Stop doing EMI math by hand.", "calc": "EMI Calculator", "input1": "500000", "input2": "8.5", "result": "10,138"},
    {"hook": "Don't guess your BMI.", "calc": "BMI Calculator", "input1": "70", "input2": "1.75", "result": "22.9"},
    {"hook": "Confused by compound interest?", "calc": "Compound Interest", "input1": "10000", "input2": "5", "result": "16,453"},
    {"hook": "Convert units instantly.", "calc": "Unit Converter", "input1": "5", "input2": "km", "result": "3.1069 miles"},
    {"hook": "Need the pH of a solution?", "calc": "pH Calculator", "input1": "0.001", "input2": "", "result": "3.0"},
    {"hook": "Solve for force in seconds.", "calc": "Force Calculator", "input1": "10", "input2": "3", "result": "30 N"}
]

# ==========================================
# 2. THE MULTI-AGENT CHAIN (GROQ)
# ==========================================
def call_groq_agent(system_prompt, user_prompt, api_key, is_json=False):
    if not api_key: return None
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "llama3-70b-8192",
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        "temperature": 0.7
    }
    if is_json: payload["response_format"] = {"type": "json_object"}
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=15)
        res.raise_for_status()
        return res.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"Agent API Error: {e}")
        return None

def get_script(api_key):
    fallback = random.choice(TOPICS)
    if not api_key:
        print("⚠️ No GROQ_API_KEY provided. Using fallback script.")
        return fallback

    print("🤖 Starting Agent Chain...")
    topic = random.choice([t['calc'] for t in TOPICS])
    
    strat_sys = "You are a genius ad strategist. You find the emotional 'purpose' behind boring math tools. Keep it under 2 sentences."
    strat_usr = f"Create a strategy for a 10-second Instagram Reel ad for the {topic} on HumpyCalculator.com. How do we make the user feel relieved or empowered?"
    strategy = call_groq_agent(strat_sys, strat_usr, api_key)
    if not strategy: return fallback
    print(f"🧠 Strategy: {strategy[:60]}...")

    copy_sys = 'Output ONLY valid JSON with keys: "hook" (max 5 words), "calc" (name), "input1" (number), "input2" (number or unit), "result" (calculated answer).'
    copy_usr = f"Write the JSON for a {topic} ad using this strategy: {strategy}"
    json_script = call_groq_agent(copy_sys, copy_usr, api_key, is_json=True)
    
    if json_script:
        try:
            final = json.loads(json_script)
            print(f"✍️ Copywriter Agent: {final}")
            return final
        except:
            return fallback
    return fallback

# ==========================================
# 3. VOICE GENERATOR
# ==========================================
async def generate_voice(text, output_path):
    try:
        import edge_tts
        print("🎙️ Generating audio...")
        communicate = edge_tts.Communicate(text, "en-US-AriaNeural", rate="+15%")
        await asyncio.wait_for(communicate.save(str(output_path)), timeout=30.0)
        print("✅ Audio generated.")
    except Exception as e:
        print(f"⚠️ TTS Error: {e}. Using silent audio.")
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "12", str(output_path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# ==========================================
# 4. HTML VIDEO TEMPLATE (Split-Screen)
# ==========================================
def build_html(script):
    # The HTML uses a split-screen layout for the "problem vs solution" story
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@600;900&display=swap');
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }}
            body {{ width: 1080px; height: 1920px; overflow: hidden; background: {THEME['dark']}; }}
            
            #canvas {{ width: 100%; height: 100%; position: relative; }}
            
            /* Split Screen */
            .split {{ position: absolute; top: 0; bottom: 0; width: 50%; }}
            .left {{ left: 0; background: #1a1a2e; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 40px; }}
            .right {{ right: 0; background: {THEME['dark']}; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 20px; }}
            
            /* Left Side: Frustration */
            .frustrated-face {{ font-size: 200px; line-height: 1; }}
            .paper {{ width: 80%; height: 300px; background: #fff; margin-top: 30px; border-radius: 8px; position: relative; }}
            .scribble {{ position: absolute; width: 100%; height: 100%; background: repeating-linear-gradient(45deg, #ff4d6d 0, #ff4d6d 5px, transparent 5px, transparent 15px); opacity: 0.3; }}
            .hook-text {{ position: absolute; top: 10%; width: 100%; text-align: center; font-size: 70px; font-weight: 900; color: #fff; line-height: 1.1; text-shadow: 0 5px 15px rgba(0,0,0,0.5); z-index: 10; }}
            
            /* Right Side: Relief */
            .relieved-face {{ font-size: 200px; line-height: 1; position: absolute; bottom: 15%; z-index: 5; }}
            .phone {{ 
                position: relative; width: 380px; height: 760px; background: #000; border-radius: 50px; 
                border: 10px solid #333; opacity: 0; transform: scale(0.8) translateY(50px);
            }}
            .screen {{ width: 100%; height: 100%; background: {THEME['bg']}; border-radius: 40px; overflow: hidden; position: relative; }}
            
            .browser {{ height: 50px; background: #fff; display: flex; align-items: center; padding: 0 15px; }}
            .url {{ flex: 1; height: 30px; background: #eee; border-radius: 15px; font-size: 14px; display: flex; align-items: center; padding-left: 15px; color: #333; font-weight: 600; }}
            
            .web {{ padding: 20px; display: flex; flex-direction: column; gap: 15px; }}
            .web h1 {{ font-size: 24px; color: {THEME['primary']}; text-align: center; font-weight: 800; }}
            
            .calc-card {{ background: #fff; padding: 20px; border-radius: 20px; border: 1px solid #ddd; }}
            .calc-title {{ font-weight: 800; color: {THEME['text']}; margin-bottom: 15px; font-size: 20px; }}
            
            .input-group {{ margin-bottom: 15px; }}
            .input-group label {{ display: block; font-size: 12px; color: #666; margin-bottom: 5px; font-weight: 600; }}
            .input-box {{ width: 100%; height: 50px; background: #f8fafc; border: 2px solid #e2e8f0; border-radius: 10px; display: flex; align-items: center; padding: 0 15px; font-size: 22px; font-weight: 800; color: {THEME['text']}; }}
            
            .btn {{ width: 100%; height: 60px; background: {THEME['primary']}; color: #fff; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 800; margin-top: 15px; }}
            
            .result-pop {{ position: absolute; bottom: 40px; left: 20px; right: 20px; background: #fff; border-radius: 20px; padding: 30px; text-align: center; opacity: 0; border: 2px solid {THEME['accent']}; }}
            .result-pop h2 {{ color: {THEME['accent']}; font-size: 16px; text-transform: uppercase; margin-bottom: 5px; }}
            .result-pop .number {{ font-size: 50px; font-weight: 900; color: {THEME['text']}; }}
            
            .cta {{ position: absolute; inset: 0; background: {THEME['primary']}; display: flex; flex-direction: column; align-items: center; justify-content: center; opacity: 0; z-index: 20; }}
            .cta h2 {{ color: #fff; font-size: 60px; font-weight: 900; margin-bottom: 20px; }}
            .cta .btn-cta {{ background: #fff; color: {THEME['primary']}; padding: 20px 40px; border-radius: 50px; font-size: 30px; font-weight: 800; }}
            .cta p {{ color: rgba(255,255,255,0.8); margin-top: 20px; font-size: 24px; }}
        </style>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.2/gsap.min.js"></script>
    </head>
    <body>
        <div id="canvas">
            <!-- Hook Text -->
            <div class="hook-text">{script.get('hook', 'Stop calculating by hand.')}</div>
            
            <!-- Left Side: Frustration -->
            <div class="split left" id="leftSide">
                <div class="frustrated-face">😫</div>
                <div class="paper"><div class="scribble"></div></div>
            </div>
            
            <!-- Right Side: Solution -->
            <div class="split right" id="rightSide">
                <div class="relieved-face" id="relievedFace">😌</div>
                <div class="phone" id="phone">
                    <div class="screen">
                        <div class="browser"><div class="url">humpycalculator.com</div></div>
                        <div class="web">
                            <h1>Compute Anything.</h1>
                            <div class="calc-card">
                                <div class="calc-title">{script.get('calc', 'Calculator')}</div>
                                <div class="input-group"><label>Value 1</label><div class="input-box" id="in1"></div></div>
                                <div class="input-group"><label>Value 2</label><div class="input-box" id="in2"></div></div>
                                <div class="btn" id="btn">Calculate</div>
                            </div>
                        </div>
                        <div class="result-pop" id="resultPop">
                            <h2>Result</h2>
                            <div class="number" id="resNum">{script.get('result', '0')}</div>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- CTA Overlay -->
            <div class="cta" id="cta">
                <h2>Try it free</h2>
                <div class="btn-cta">humpycalculator.com</div>
                <p>Link in bio</p>
            </div>
        </div>

        <script>
            const tl = gsap.timeline();
            
            // 0-3s: Hook - Left side is visible
            tl.to(".hook-text", {{ duration: 0.5, opacity: 1, y: 0 }}, 0.5);
            tl.to("#leftSide", {{ duration: 0.5, opacity: 0, x: -100 }}, 3.0);
            tl.to(".hook-text", {{ duration: 0.5, opacity: 0 }}, 3.0);
            
            // 3-5s: Right side expands, phone appears
            tl.to("#rightSide", {{ duration: 0.5, x: "-50%", width: "100%" }}, 3.2);
            tl.to("#phone", {{ duration: 0.8, opacity: 1, scale: 1, y: 0 }}, 3.5);
            
            // 5-7s: Typing
            tl.call(() => {{
                const el = document.getElementById('in1');
                let text = "{script.get('input1', '10')}";
                let i = 0;
                let int = setInterval(() => {{ el.innerText = text.slice(0, i); i++; if(i > text.length) clearInterval(int); }}, 80);
            }}, null, 5.0);
            
            tl.call(() => {{
                const el = document.getElementById('in2');
                let text = "{script.get('input2', '20')}";
                let i = 0;
                let int = setInterval(() => {{ el.innerText = text.slice(0, i); i++; if(i > text.length) clearInterval(int); }}, 80);
            }}, null, 5.8);
            
            // 7-9s: Calculate and show result
            tl.to("#btn", {{ duration: 0.1, scale: 0.95 }}, 7.5);
            tl.to("#btn", {{ duration: 0.1, scale: 1 }}, 7.7);
            tl.to("#resultPop", {{ duration: 0.5, opacity: 1, y: 0 }}, 7.8);
            
            // 9-12s: CTA
            tl.to("#phone", {{ duration: 0.5, scale: 0.9, opacity: 0 }}, 9.5);
            tl.to("#cta", {{ duration: 0.5, opacity: 1 }}, 9.8);
            tl.from("#cta h2", {{ duration: 0.5, y: 30, opacity: 0 }}, 10.0);
            tl.from(".btn-cta", {{ duration: 0.5, scale: 0, ease: "back.out(2)" }}, 10.3);
        </script>
    </body>
    </html>
    """
    return html

# ==========================================
# 5. MAIN RENDER & EXECUTION
# ==========================================
def render_video(html, output_file, audio_file):
    print("🎬 Starting video rendering at 15fps...")
    
    html_file = "temp.html"
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)
        
    from playwright.sync_api import sync_playwright
    
    fps = 15
    frames = 12 * fps
    
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
        "-i", str(audio_file), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(output_file)
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu"])
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        page.goto(f"file://{os.path.abspath(html_file)}", timeout=30000)
        page.wait_for_timeout(1000)
        
        start_time = time.time()
        for f in range(frames):
            page.evaluate(f"gsap.globalTimeline.time({f / fps})")
            frame_bytes = page.screenshot(type="jpeg", quality=60)
            ff.stdin.write(frame_bytes)
            if f % 30 == 0:
                print(f"  ⏳ Rendered {f}/{frames} frames ({(time.time() - start_time):.1f}s)")
            
        browser.close()
        
    ff.stdin.close()
    ff.wait()
    os.remove(html_file)
    print(f"✅ Video rendered in {(time.time() - start_time)/60:.1f} minutes!")

def main():
    print("Starting Ad Generator...")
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
            "-F", "caption=Here is your new split-screen ad!",
            "-F", f"video=@{output_video}"
        ])
        print("Sent!")

if __name__ == "__main__":
    main()
