# Lumo — Phase 1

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
- Voice, laptop control, commands, internet search (agle phases)
- Memory encrypt nahi hai, plain files hain
- RUK JA agle step ko rokta hai; chal rahi AI request khatam hone tak wait hota hai
- Secrets chhupane wala filter har password nahi pakad sakta, password chat mein mat likho
- Chat cloud AI ko jaati hai; free tier ke data terms padh lo

## Dhyan rahe
- "BHOOL JA" yaad, log aur jis chat se yaad bani use mitata hai. Doosri chat mein wahi baat dusre shabdon mein ho to CHAT > MITAO se hatao
- Real Gemini key ke saath abhi test nahi hua; tests nakli AI se chalte hain
- Window wala app abhi kisi asli laptop pe nahi chala; UI browser mein check hua hai
