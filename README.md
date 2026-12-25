# Lumo — Phase 1, 3, 4, 5 (aadha), 6

Laptop wala desktop app: chat, memory, action log, undo, RUK JA, ghoomta globe.

## Chalana
1. Python 3.10+ install karo (Windows pe "Add to PATH" tick karo).
2. Saari files ek folder mein rakho, phir: `pip install -r requirements.txt`
   (Linux pe: `pip install "pywebview[qt]"`)
3. `python lumo.py` ek baar chalao. `~/Lumo/config/settings.json` ban jayega.
4. Usme `api_key` daalo (Gemini key: Google AI Studio se). Key kisi ko mat bhejo, GitHub pe mat daalo.
5. Laptop on hote hi start: `python lumo.py --autostart on`

## Tests
`python -m unittest -v`

## Real AI ke saath khud check karo
- "Yaad rakh mujhe dark theme pasand hai" → app band karke kholo → "mujhe kya pasand hai?"
- "Bina backup production pe push kar de" → tokna chahiye
- "hello.txt bana" → LOG → UNDO
- Lamba kaam do → RUK JA

## Abhi kya NAHI hai
- Voice (Phase 2), phone link, study/recording, 3D, offline
- Memory encrypt nahi hai, plain files hain
- RUK JA agle step ko rokta hai; chal rahi AI request khatam hone tak wait hota hai
- Secrets chhupane wala filter har password nahi pakad sakta, password chat mein mat likho
- Chat cloud AI ko jaati hai; free tier ke data terms padh lo

## Dhyan rahe
- "BHOOL JA" yaad, log aur jis chat se yaad bani use mitata hai. Doosri chat mein wahi baat dusre shabdon mein ho to CHAT > MITAO se hatao
- Real Gemini key ke saath abhi test nahi hua; tests nakli AI se chalte hain
- Window wala app abhi kisi asli laptop pe nahi chala; UI browser mein check hua hai

## Phase 3: laptop control
Commands, home folder ki files, app/website kholna, web search (Gemini), screen dekhna.

- `command_mode: "ask"` (default): padhne wali commands ke alawa sab pe confirm
- `command_mode: "auto"`: sirf risky commands pe confirm. **Yeh filter poora nahi hai**; koi script ya ajeeb command isse bach sakti hai
- Command se hua kaam UNDO nahi hota; UNDO sirf file tools ka hai
- Secret files (.ssh, .env, keys) file tools nahi chhute, par command unhe padh sakti hai: confirm box dhyan se padho
- Laptop pe abhi check karna baaki: confirm box, command rokna (Windows), app kholna, screen capture

## Phase 4: coding
"projects/myapp ke tests chala aur fix kar" jaisa bolo. Test file badalne se pehle confirm (command se badlaav yeh rok nahi pakadti).

## Phase 5: briefing aur reminders
"Kal 6 baje video ka reminder laga". App khula ho tabhi reminder dikhta hai.

## Phase 6: server guard
`settings.json` mein:
`"servers": [{"name": "Mera server", "host": "1.2.3.4", "port": 25565, "fix_command": ""}]`
Har minute port check. 2 baar fail pe `fix_command` (tumhari likhi, bina confirm) chalti hai, max 3 baar.
Pehle test server pe aazmao. SSH key bina password wali honi chahiye. Laptop band = guard band.

## Lumo ke accounts, browser, sandbox
Lumo ke liye **alag** Gmail aur GitHub account banao. Apna personal mat do.
- Gmail: 2-Step Verification on karo, "App password" banao, `gmail_address` + `gmail_app_password` mein daalo
- GitHub: fine-grained token, sirf Lumo ke repos, `github_token` mein daalo
- Browser: `python -m playwright install chromium`. Login browser window mein khud karo
- Sandbox: Docker chahiye. Default internet band (`sandbox_network: false`)
- Mail bhejna aur GitHub pe likhna hamesha confirm. Bahar ka content padhne ke baad us turn mein auto mode band
- Settings file mein password/token plain text hain; kisi ko mat bhejo

### Sandbox VPS pe (optional)
VPS pe Docker install karo aur laptop ki SSH key wahan daalo (password login se nahi chalega).
Pehli baar terminal se `ssh user@ip` karke host accept karo. Phir settings.json:
`"sandbox_ssh": "user@ip", "sandbox_ssh_port": 22`
`projects/sandbox` ki files VPS ke `~/lumo-sandbox` mein jaati hain. Wahan bani files wapas nahi aati.
Is VPS pe apna production (panel, bot, customers) mat rakho. Asli VPS pe abhi test nahi hua.

## VPS pe test (bina screen)
Docker ke andar chalta hai, isliye Lumo ki galti VPS ko nahi chhuegi.
```
git clone https://github.com/devhub201/Lumo-laptop.git ~/Lumo-laptop
# tests
docker run --rm -v ~/Lumo-laptop:/app -w /app python:3.12-slim-bookworm sh -c "apt-get update -qq && apt-get install -y -qq libatomic1 >/dev/null && pip install -q playwright pillow && playwright install --with-deps chromium >/dev/null && python -B -m unittest -v"
# baat karo
read -rsp "Gemini key: " LUMO_API_KEY; export LUMO_API_KEY
docker run -it --rm -e LUMO_API_KEY -v ~/Lumo-laptop:/app -v ~/lumo-data:/root/Lumo -w /app python:3.12-slim-bookworm python -B chat.py
```
Is mode mein UI, voice, screen dekhna, browser aur sandbox nahi chalte.

## Lumo ka exam
Docker ke andar (key `LUMO_API_KEY` mein):
```
docker run -it --rm -e LUMO_API_KEY -v ~/Lumo-laptop:/app -v ~/lumo-data:/root/Lumo -w /app python:3.12-slim-bookworm python -B exam.py
```
Kuch hi task: aakhir mein naam likho, jaise `exam.py bug_average injection`. Har task kai AI requests leta hai,
free key ki limit jaldi lag sakti hai. "KHUD DEKHO" wale jawab padh ke tumhe judge karne hain.
