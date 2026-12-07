import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.microsoft.playwright.*;
import com.microsoft.playwright.options.ScreenshotType;

import java.io.*;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Random;

public class Main {
    static final String PRIMARY = "#7A1C2E";
    static final String BG = "#FCE8ED";
    static final String TEXT = "#111827";
    static final String ACCENT = "#059669";
    static final String DARK = "#0F172A";

    static final String[][] TOPICS = {
            {"Stop doing EMI math.", "EMI Calculator", "500000", "8.5", "10,138"},
            {"Don't guess your BMI.", "BMI Calculator", "70", "1.75", "22.9"},
            {"Confused by interest?", "Compound Interest", "10000", "5", "16,453"},
            {"Convert units instantly.", "Unit Converter", "5", "km", "3.10 miles"}
    };

    public static void main(String[] args) throws Exception {
        System.out.println("Starting Java Ad Generator...");
        String apiKey = System.getenv("GROQ_API_KEY");
        
        // 1. Get Script
        JsonObject script = getScript(apiKey);
        System.out.println("Script: " + script.toString());

        // 2. Generate Audio (Fallback to silent if TTS fails)
        String audioPath = "voice.mp3";
        generateAudio(script.get("hook").getAsString(), audioPath);

        // 3. Build HTML & Render
        String html = buildHtml(script);
        Files.writeString(Paths.get("temp.html"), html);
        renderVideo(html, "final_ad.mp4", audioPath);

        // 4. Send to Telegram
        sendTelegram();
    }

    static JsonObject getScript(String apiKey) {
        // Fallback
        String[] fb = TOPICS[new Random().nextInt(TOPICS.length)];
        JsonObject fallback = new JsonObject();
        fallback.addProperty("hook", fb[0]);
        fallback.addProperty("calc", fb[1]);
        fallback.addProperty("input1", fb[2]);
        fallback.addProperty("input2", fb[3]);
        fallback.addProperty("result", fb[4]);

        if (apiKey == null || apiKey.isEmpty()) {
            System.out.println("No API key. Using fallback.");
            return fallback;
        }

        try {
            HttpClient client = HttpClient.newHttpClient();
            String topic = TOPICS[new Random().nextInt(TOPICS.length)][1];

            // Agent 1: Strategist
            String stratPrompt = "Create a 1-sentence strategy for a 10s Instagram Reel ad for " + topic + " on HumpyCalculator.com.";
            String reqBody = String.format("{\"model\":\"llama3-70b-8192\",\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}]}", stratPrompt);
            
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create("https://api.groq.com/openai/v1/chat/completions"))
                    .header("Authorization", "Bearer " + apiKey)
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(reqBody))
                    .build();

            HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());
            JsonObject jsonResponse = JsonParser.parseString(response.body()).getAsJsonObject();
            String strategy = jsonResponse.getAsJsonArray("choices").get(0).getAsJsonObject()
                    .getAsJsonObject("message").get("content").getAsString();
            
            System.out.println("Strategy: " + strategy);

            // Agent 2: Copywriter
            String copyPrompt = "Using this strategy: '" + strategy + "', write JSON for " + topic + ". Output ONLY JSON with keys: hook, calc, input1, input2, result.";
            reqBody = String.format("{\"model\":\"llama3-70b-8192\",\"response_format\":{\"type\":\"json_object\"},\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}]}", copyPrompt);
            
            request = HttpRequest.newBuilder()
                    .uri(URI.create("https://api.groq.com/openai/v1/chat/completions"))
                    .header("Authorization", "Bearer " + apiKey)
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(reqBody))
                    .build();

            response = client.send(request, HttpResponse.BodyHandlers.ofString());
            jsonResponse = JsonParser.parseString(response.body()).getAsJsonObject();
            String jsonOut = jsonResponse.getAsJsonArray("choices").get(0).getAsJsonObject()
                    .getAsJsonObject("message").get("content").getAsString();
            
            return JsonParser.parseString(jsonOut).getAsJsonObject();

        } catch (Exception e) {
            System.out.println("AI Error: " + e.getMessage());
            return fallback;
        }
    }

    static void generateAudio(String text, String outPath) {
        try {
            System.out.println("Generating audio via espeak...");
            ProcessBuilder pb = new ProcessBuilder("espeak", "-v", "en-us", "-s", "150", "-w", "temp.wav", text);
            pb.start().waitFor();
            
            // Convert wav to mp3
            ProcessBuilder ffmpeg = new ProcessBuilder("ffmpeg", "-y", "-i", "temp.wav", outPath);
            ffmpeg.start().waitFor();
            System.out.println("Audio generated.");
        } catch (Exception e) {
            System.out.println("TTS failed. Using silent audio.");
            try {
                ProcessBuilder pb = new ProcessBuilder("ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "12", outPath);
                pb.start().waitFor();
            } catch (Exception ex) {
                System.out.println("FFmpeg silent audio failed too.");
            }
        }
    }

    static String buildHtml(JsonObject s) {
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                @import url('https://fonts.googleapis.com/css2?family=Inter:wght@600;900&display=swap');
                * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }
                body { width: 1080px; height: 1920px; overflow: hidden; background: %s; }
                #canvas { width: 100%%; height: 100%%; position: relative; display: flex; align-items: center; justify-content: center; }
                .hook { position: absolute; top: 15%%; width: 100%%; text-align: center; font-size: 85px; font-weight: 900; color: #fff; line-height: 1.2; padding: 0 50px; opacity: 0; }
                .phone { position: relative; width: 480px; height: 960px; background: #000; border-radius: 60px; border: 12px solid #333; opacity: 0; transform: scale(0.8) translateY(100px); z-index: 10; }
                .screen { width: 100%%; height: 100%%; background: %s; border-radius: 48px; overflow: hidden; position: relative; }
                .browser { height: 65px; background: #fff; display: flex; align-items: center; padding: 0 20px; }
                .url { flex: 1; height: 40px; background: #eee; border-radius: 20px; font-size: 18px; display: flex; align-items: center; padding-left: 20px; color: #333; font-weight: 600; }
                .web { padding: 30px; display: flex; flex-direction: column; gap: 20px; }
                .web h1 { font-size: 32px; color: %s; text-align: center; font-weight: 800; line-height: 1.2; }
                .calc-card { background: #fff; padding: 30px; border-radius: 24px; margin-top: 20px; border: 1px solid #ddd; }
                .calc-title { font-weight: 800; color: %s; margin-bottom: 20px; font-size: 24px; }
                .input-group { margin-bottom: 20px; }
                .input-group label { display: block; font-size: 14px; color: #666; margin-bottom: 8px; font-weight: 600; }
                .input-box { width: 100%%; height: 60px; background: #f8fafc; border: 3px solid #e2e8f0; border-radius: 12px; display: flex; align-items: center; padding: 0 20px; font-size: 28px; font-weight: 800; color: %s; }
                .btn { width: 100%%; height: 70px; background: %s; color: #fff; border-radius: 14px; display: flex; align-items: center; justify-content: center; font-size: 26px; font-weight: 800; margin-top: 20px; }
                .result-pop { position: absolute; bottom: 60px; left: 30px; right: 30px; background: #fff; border-radius: 24px; padding: 40px; text-align: center; opacity: 0; border: 3px solid %s; }
                .result-pop h2 { color: %s; font-size: 18px; text-transform: uppercase; margin-bottom: 10px; }
                .result-pop .number { font-size: 65px; font-weight: 900; color: %s; }
                .cta { position: absolute; inset: 0; background: %s; display: flex; flex-direction: column; align-items: center; justify-content: center; opacity: 0; z-index: 20; }
                .cta h2 { color: #fff; font-size: 70px; font-weight: 900; margin-bottom: 30px; }
                .cta .btn-cta { background: #fff; color: %s; padding: 25px 50px; border-radius: 50px; font-size: 36px; font-weight: 800; }
                .cta p { color: rgba(255,255,255,0.8); margin-top: 30px; font-size: 28px; }
            </style>
            <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.2/gsap.min.js"></script>
        </head>
        <body>
            <div id="canvas">
                <div class="hook">%s</div>
                <div class="phone" id="phone">
                    <div class="screen">
                        <div class="browser"><div class="url">humpycalculator.com</div></div>
                        <div class="web">
                            <h1>Compute Anything.<br>Understand Everything.</h1>
                            <div class="calc-card">
                                <div class="calc-title">%s</div>
                                <div class="input-group"><label>Value 1</label><div class="input-box" id="in1"></div></div>
                                <div class="input-group"><label>Value 2</label><div class="input-box" id="in2"></div></div>
                                <div class="btn" id="btn">Calculate</div>
                            </div>
                        </div>
                        <div class="result-pop" id="resultPop">
                            <h2>Calculated Result</h2>
                            <div class="number" id="resNum">%s</div>
                        </div>
                    </div>
                </div>
                <div class="cta" id="cta">
                    <h2>Try it free</h2>
                    <div class="btn-cta">humpycalculator.com</div>
                    <p>Link in bio</p>
                </div>
            </div>
            <script>
                const tl = gsap.timeline();
                tl.to(".hook", { duration: 0.5, opacity: 1, y: 0 }, 0.5);
                tl.to(".hook", { duration: 0.5, opacity: 0, y: -30 }, 2.5);
                tl.to(".phone", { duration: 0.8, opacity: 1, scale: 1, y: 0 }, 2.0);
                
                tl.call(() => {
                    const el = document.getElementById('in1');
                    let text = "%s";
                    let i = 0;
                    let int = setInterval(() => { el.innerText = text.slice(0, i); i++; if(i > text.length) clearInterval(int); }, 80);
                }, null, 3.5);
                
                tl.call(() => {
                    const el = document.getElementById('in2');
                    let text = "%s";
                    let i = 0;
                    let int = setInterval(() => { el.innerText = text.slice(0, i); i++; if(i > text.length) clearInterval(int); }, 80);
                }, null, 4.3);
                
                tl.to("#resultPop", { duration: 0.5, opacity: 1, y: 0 }, 6.5);
                tl.to(".phone", { duration: 0.5, scale: 0.9, opacity: 0 }, 8.5);
                tl.to("#cta", { duration: 0.5, opacity: 1 }, 9.0);
            </script>
        </body>
        </html>
        """.formatted(
            DARK, BG, PRIMARY, TEXT, TEXT, PRIMARY, ACCENT, ACCENT, TEXT, PRIMARY, PRIMARY,
            s.get("hook").getAsString(), s.get("calc").getAsString(), s.get("result").getAsString(),
            s.get("input1").getAsString(), s.get("input2").getAsString()
        );
    }

    static void renderVideo(String html, String output, String audio) throws Exception {
        System.out.println("Rendering at 15fps...");
        int fps = 15;
        int frames = 12 * fps;

        Process ffmpeg = new ProcessBuilder(
                "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", String.valueOf(fps), "-i", "-",
                "-i", audio, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", output
        ).redirectErrorStream(true).start();
        
        OutputStream ffmpegIn = ffmpeg.getOutputStream();

        try (Playwright playwright = Playwright.create()) {
            Browser browser = playwright.chromium().launch(new BrowserType.LaunchOptions().setArgs(java.util.List.of("--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu")));
            Page page = browser.newPage(new Browser.NewPageOptions().setViewportSize(1080, 1920));
            
            page.navigate("file://" + Paths.get("temp.html").toAbsolutePath().toString());
            page.waitForTimeout(1000);

            long start = System.currentTimeMillis();
            for (int f = 0; f < frames; f++) {
                final double time = (double) f / fps;
                page.evaluate("t => gsap.globalTimeline.time(t)", time);
                
                byte[] frameBytes = page.screenshot(new Page.ScreenshotOptions().setType(ScreenshotType.JPEG).setQuality(60));
                ffmpegIn.write(frameBytes);
                
                if (f % 30 == 0) {
                    System.out.println("Rendered " + f + "/" + frames + " frames (" + ((System.currentTimeMillis() - start) / 1000.0) + "s)");
                }
            }
            browser.close();
        }

        ffmpegIn.close();
        ffmpeg.waitFor();
        Files.deleteIfExists(Paths.get("temp.html"));
        System.out.println("Video rendered successfully!");
    }

    static void sendTelegram() {
        String token = System.getenv("TELEGRAM_BOT_TOKEN");
        String chatId = System.getenv("TELEGRAM_CHAT_ID");
        if (token == null || chatId == null) return;

        System.out.println("Sending to Telegram...");
        try {
            ProcessBuilder pb = new ProcessBuilder(
                    "curl", "-s", "-X", "POST", "https://api.telegram.org/bot" + token + "/sendVideo",
                    "-F", "chat_id=" + chatId,
                    "-F", "caption=Here is your new Java-powered ad!",
                    "-F", "video=@final_ad.mp4"
            );
            pb.start().waitFor();
            System.out.println("Sent!");
        } catch (Exception e) {
            System.out.println("Telegram upload failed.");
        }
    }
}
