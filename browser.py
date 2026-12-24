"""Lumo ka apna browser (alag profile). Playwright ek hi thread se chalta hai, isliye worker."""
import queue
import threading


class Browser:
    def __init__(self, profile, headless=False):
        self.profile, self.headless = str(profile), headless
        self.jobs, self.worker = queue.Queue(), None

    def _loop(self):
        context = playwright = None
        while True:
            fn, result = self.jobs.get()
            try:
                if fn is None:
                    break
                if context is None:
                    from playwright.sync_api import sync_playwright
                    playwright = sync_playwright().start()
                    context = playwright.chromium.launch_persistent_context(self.profile, headless=self.headless)
                page = context.pages[-1] if context.pages else context.new_page()
                result.put((True, fn(page)))
            except Exception as exc:
                result.put((False, str(exc)[:300]))
                if context is not None and "closed" in str(exc).lower():
                    playwright.stop()
                    context = None
        if context:
            context.close()
            playwright.stop()
        result.put((True, None))

    def _do(self, fn):
        if not self.worker or not self.worker.is_alive():
            self.worker = threading.Thread(target=self._loop, daemon=True)
            self.worker.start()
        result = queue.Queue()
        self.jobs.put((fn, result))
        ok, value = result.get(timeout=90)
        if not ok:
            raise ValueError(f"Browser: {value}")
        return value

    @staticmethod
    def _text(page):
        return f"{page.title()} | {page.url}\n{page.inner_text('body')[:8000]}"

    def open(self, url):
        if not url.startswith(("https://", "http://")):
            raise ValueError("Sirf http/https link.")
        return self._do(lambda p: (p.goto(url, timeout=45000), self._text(p))[1])

    def read(self):
        return self._do(self._text)

    def click(self, text):
        def act(page):
            page.get_by_text(text, exact=False).first.click(timeout=10000)
            page.wait_for_load_state()
            return self._text(page)
        return self._do(act)

    def type(self, field, text):
        def act(page):
            box = page.get_by_label(field).or_(page.get_by_placeholder(field)).first
            if box.get_attribute("type", timeout=10000) == "password":
                raise ValueError("Password Lumo nahi bharta. Browser window mein khud login karo.")
            box.fill(text)
            return "Likh diya"
        return self._do(act)

    def close(self):
        if self.worker and self.worker.is_alive():
            self._do(None)
