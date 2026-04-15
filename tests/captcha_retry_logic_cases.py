
from utils.xianyu_slider_stealth import XianyuSliderStealth


class FakeElement:
    def __init__(self, text="", visible=True, raise_on_evaluate=False):
        self._text = text
        self._visible = visible
        self._raise_on_evaluate = raise_on_evaluate
        self.evaluate_clicked = False
        self.click_called = False

    def is_visible(self):
        return self._visible

    def text_content(self):
        return self._text

    def evaluate(self, script):
        if self._raise_on_evaluate:
            raise RuntimeError("evaluate failed")
        self.evaluate_clicked = True
        return None

    def click(self):
        self.click_called = True


class FakeContext:
    def __init__(self, elements=None):
        self._elements = elements or {}

    def query_selector(self, selector):
        return self._elements.get(selector)


class FakeFrame(FakeContext):
    def __init__(self, html="", elements=None):
        super().__init__(elements=elements)
        self._html = html

    def content(self):
        return self._html


class FakePage(FakeContext):
    def __init__(self, html="", elements=None, frames=None):
        super().__init__(elements=elements)
        self._html = html
        self.frames = frames or []

    def content(self):
        return self._html


def _new_slider(page, frame=None):
    slider = XianyuSliderStealth.__new__(XianyuSliderStealth)
    slider.pure_user_id = "test"
    slider.page = page
    if frame is not None:
        slider._detected_slider_frame = frame
    return slider


def test_check_verification_failure_returns_retry_element_from_detected_frame(monkeypatch):
    monkeypatch.setattr("utils.xianyu_slider_stealth.time.sleep", lambda *_args, **_kwargs: None)

    retry_el = FakeElement(text="验证失败，点击框体重试", visible=True)
    frame = FakeFrame(
        html="<div>验证失败，点击框体重试</div>",
        elements={"text=验证失败": retry_el},
    )
    page = FakePage(html="<div>正常页面</div>", frames=[frame])
    slider = _new_slider(page=page, frame=frame)

    has_failure, retry_element = slider.check_verification_failure()

    assert has_failure is True
    assert retry_element is retry_el


def test_check_verification_failure_searches_frames_when_main_page_has_no_failure(monkeypatch):
    monkeypatch.setattr("utils.xianyu_slider_stealth.time.sleep", lambda *_args, **_kwargs: None)

    frame_retry_el = FakeElement(text="请重试", visible=True)
    frame = FakeFrame(
        html="<div>验证码错误，请重试</div>",
        elements={"text=请重试": frame_retry_el},
    )
    page = FakePage(html="<div>页面正常</div>", frames=[frame])
    slider = _new_slider(page=page)

    has_failure, retry_element = slider.check_verification_failure()

    assert has_failure is True
    assert retry_element is frame_retry_el


def test_click_retry_button_prefers_javascript_click(monkeypatch):
    monkeypatch.setattr("utils.xianyu_slider_stealth.time.sleep", lambda *_args, **_kwargs: None)

    retry_el = FakeElement(text="重试", visible=True)
    page = FakePage(html="<div>normal</div>")
    slider = _new_slider(page=page)

    assert slider.click_retry_button(retry_el) is True
    assert retry_el.evaluate_clicked is True
    assert retry_el.click_called is False
