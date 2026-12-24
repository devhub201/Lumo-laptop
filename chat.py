"""Lumo terminal mein (bina screen wale VPS ke liye). Chalao: python chat.py"""
from brain import Brain
from store import Store


def ask(question):
    return input(f"\n[CONFIRM] {question}\nHaan? (y/N): ").strip().lower() == "y"


def main():
    store = Store()
    brain = Brain(store)
    brain.confirm = ask
    print(f"Lumo ready. Data: {store.root}\n/log /yaad /exit, kaam rokne ko Ctrl+C")
    while True:
        try:
            text = input("\nTum: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text == "/exit":
            break
        if text == "/log":
            for a in store.actions()[-15:]:
                print("-", a["what"])
        elif text == "/yaad":
            for m in store.memories():
                print("-", m["text"])
        elif text:
            try:
                print("Lumo:", brain.reply(text))
            except KeyboardInterrupt:
                brain.stop.set()
                print("Ruk gaya.")
            except Exception as exc:  # har error dikhna chahiye
                print("ERROR:", exc)
    brain.browser.close()


if __name__ == "__main__":
    main()
