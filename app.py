import os
import json
import requests
import urllib.request
import urllib.error
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

HTML = r"""
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JARVIS - Assistant IA</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#050b16;color:#eaf7ff;font-family:Arial,sans-serif}
header{padding:22px;text-align:center;border-bottom:1px solid #123b55}
header h1{margin:0;color:#35d9ff;letter-spacing:7px}
header p{color:#7b9bad;font-size:12px}
main{max-width:850px;margin:25px auto;padding:15px}
.orb{width:105px;height:105px;margin:25px auto;border-radius:50%;
background:radial-gradient(circle,#b8f8ff 0%,#16bce9 25%,#075078 60%,#06101e 75%);
box-shadow:0 0 25px #13bce9,0 0 65px #0876a5;animation:pulse 3s infinite}
@keyframes pulse{50%{box-shadow:0 0 45px #13bce9,0 0 90px #0876a5}}
#status{text-align:center;color:#35d9ff;font-size:13px;margin:15px}
#chat{height:52vh;min-height:300px;overflow-y:auto;padding:15px;
background:#081525;border:1px solid #12415c;border-radius:14px}
.msg{padding:13px 15px;margin:12px 0;border-radius:12px;line-height:1.5;white-space:pre-wrap}
.user{background:#123b55;margin-left:12%}
.jarvis{background:#102334;margin-right:12%;border:1px solid #16445d}
form{display:flex;gap:10px;margin-top:15px}
input{flex:1;min-width:0;background:#0b1c2d;color:white;border:1px solid #176080;
border-radius:10px;padding:15px;font-size:16px;outline:none}
button{background:#08a9d2;color:white;border:0;border-radius:10px;padding:0 22px;
font-weight:bold;cursor:pointer}
button:disabled{opacity:.5}
#clear{display:block;margin:15px auto;background:transparent;border:1px solid #176080;padding:10px}
footer{text-align:center;color:#527184;font-size:11px;margin:20px}
</style>
</head>
<body>
<header>
<h1>J.A.R.V.I.S</h1>
<p>JUST A RATHER VERY INTELLIGENT SYSTEM</p>
</header>
<main>
<div class="orb"></div>
<div id="status">SYSTÈME EN LIGNE</div>
<div id="chat"></div>
<form id="form">
<input id="message" placeholder="Parle à JARVIS..." autocomplete="off" required>
<button id="send">ENVOYER</button>
</form>
<button id="clear" onclick="clearChat()">EFFACER LA CONVERSATION</button>
</main>
<footer>JARVIS AI • INTERFACE PERSONNELLE</footer>
<script>
const chat=document.getElementById("chat");
const statusText=document.getElementById("status");
const input=document.getElementById("message");
const send=document.getElementById("send");
let history=[];
try { history=JSON.parse(localStorage.getItem("jarvis_history")||"[]"); } catch(e) { history=[]; }

function addMessage(text,who){
 const div=document.createElement("div");
 div.className="msg "+who;
 div.textContent=(who==="user"?"TOI : ":"JARVIS : ")+text;
 chat.appendChild(div);
 chat.scrollTop=chat.scrollHeight;
}
function showHistory(){
 chat.innerHTML="";
 history.forEach(m=>addMessage(m.text,m.role==="user"?"user":"jarvis"));
}
showHistory();
if(history.length===0) addMessage("Bonjour. Je suis JARVIS. Comment puis-je vous aider ?","jarvis");

document.getElementById("form").addEventListener("submit",async e=>{
 e.preventDefault();
 const message=input.value.trim();
 if(!message)return;
 addMessage(message,"user");
 history.push({role:"user",text:message});
 input.value="";
 send.disabled=true;
 statusText.textContent="JARVIS RÉFLÉCHIT...";
 try{
  const response=await fetch("/chat",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify({message:message,history:history.slice(-12)})
  });
  const data=await response.json();
  if(!response.ok) throw new Error(data.error||"Erreur serveur");
  addMessage(data.reply,"jarvis");
  history.push({role:"assistant",text:data.reply});
  localStorage.setItem("jarvis_history",JSON.stringify(history.slice(-40)));
  statusText.textContent="SYSTÈME EN LIGNE";
 }catch(err){
  addMessage("Désolé, une erreur est survenue : "+err.message,"jarvis");
  statusText.textContent="ERREUR DE CONNEXION";
 }finally{
  send.disabled=false;
  input.focus();
 }
});
function clearChat(){
 history=[];
 localStorage.removeItem("jarvis_history");
 chat.innerHTML="";
 addMessage("Conversation effacée. Je suis prêt.","jarvis");
 statusText.textContent="SYSTÈME EN LIGNE";
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return jsonify({"error": "La clé GEMINI_API_KEY n'est pas configurée sur Render."}), 500

    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()
    history = data.get("history", [])

    if not message:
        return jsonify({"error": "Message vide."}), 400

    contents = []
    for item in history[-12:]:
        role = "model" if item.get("role") == "assistant" else "user"
        text = str(item.get("text", "")).strip()
        if text:
            contents.append({"role": role, "parts": [{"text": text}]})

    if not contents or contents[-1]["parts"][0]["text"] != message:
        contents.append({"role": "user", "parts": [{"text": message}]})

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        "models/gemini-3.8-flash:generateContent"
    )

    payload = {
        "system_instruction": {
            "parts": [{
                "text": "Tu es JARVIS, un assistant intelligent, serviable et "
                        "respectueux. Tu réponds toujours en français, clairement "
                        "et naturellement. Tu aides l'utilisateur comme un assistant "
                        "personnel. Tu ne prétends pas avoir fait une action si tu "
                        "ne l'as pas réellement faite."
            }]
        },
        "contents": contents,
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1500}
    }

    try:
        result = requests.post(
            url,
            headers={"x-goog-api-key": api_key},
            json=payload,
            timeout=180
        )
        result.raise_for_status()
        answer = result.json()["candidates"][0]["content"]["parts"][0]["text"]
        return jsonify({"reply": answer})
    except requests.exceptions.HTTPError:
        try:
            detail = result.json().get("error", {}).get("message", "Erreur Gemini")
        except Exception:
            detail = "Erreur du service Gemini."
        return jsonify({"error": detail}), result.status_code
    except Exception as error:
        return jsonify({"error": str(error)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
