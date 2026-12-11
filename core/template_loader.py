"""
Template loader that translates the static text of the templates to Hindi when the website language is Hindi.
Template tags / variables are left untouched; only the text between them is looked up in ui_strings.HI.
Compiled templates are cached per language.
"""
import re
import threading

from django.template import Origin, TemplateDoesNotExist
from django.template.loaders.base import Loader as BaseLoader
from django.template.loaders.filesystem import Loader as FsLoader
from django.template.loaders.app_directories import Loader as AppLoader

from .ui_strings import HI

_local = threading.local()
TAG = re.compile(r"(\{%.*?%\}|\{\{.*?\}\}|\{#.*?#\})", re.S)
HTML_TAG = re.compile(r"(<[^>]*>)")
ATTR = re.compile(r'((?:placeholder|title|alt|aria-label)=")([^"]*)(")')
SCRIPT = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>)", re.S | re.I)
PH = "\ue000{}\ue001"
PH_RE = re.compile("(\ue000\\d+\ue001)")


def set_language(lang):
    _local.lang = lang


def get_language():
    return getattr(_local, "lang", "en")


def _tr(piece):
    core = re.sub(r"\s+", " ", piece).strip()
    if not core:
        return piece
    hi = HI.get(core)
    if hi is None:
        return piece
    lead = piece[: len(piece) - len(piece.lstrip())]
    trail = piece[len(piece.rstrip()):]
    return lead + hi + trail


def translate_source(src):
    toks = []

    def hold(m):
        toks.append(m.group(0))
        return PH.format(len(toks) - 1)

    s = TAG.sub(hold, src)
    out = []
    for part in SCRIPT.split(s):
        if part.lower().startswith(("<script", "<style")):
            # translate only data-driven UI strings inside scripts is not needed; keep code as is
            out.append(part)
            continue
        res = []
        for seg in HTML_TAG.split(part):
            if seg.startswith("<") and seg.endswith(">"):
                res.append(ATTR.sub(lambda m: m.group(1) + _tr(m.group(2)) + m.group(3), seg))
            else:
                res.append("".join(_tr(p) if not PH_RE.fullmatch(p) else p for p in PH_RE.split(seg)))
        out.append("".join(res))
    s = "".join(out)
    return re.sub("\ue000(\\d+)\ue001", lambda m: toks[int(m.group(1))], s)


class Loader(BaseLoader):
    def __init__(self, engine, loaders):
        super().__init__(engine)
        self.loaders = [engine.find_template_loader(l) for l in loaders]
        self.cache = {}

    def get_template(self, template_name, skip=None):
        lang = get_language()
        key = (template_name, lang, tuple(o.loader for o in skip) if skip else ())
        if key not in self.cache:
            self.cache[key] = self._build(template_name, lang, skip)
        t = self.cache[key]
        if isinstance(t, TemplateDoesNotExist):
            raise t
        return t

    def _build(self, name, lang, skip):
        tried = []
        for loader in self.loaders:
            try:
                for origin in loader.get_template_sources(name):
                    if skip is not None and origin in skip:
                        continue
                    try:
                        contents = loader.get_contents(origin)
                    except TemplateDoesNotExist:
                        tried.append((origin, "Source does not exist"))
                        continue
                    if lang == "hi":
                        contents = translate_source(contents)
                    from django.template.base import Template
                    return Template(contents, Origin(origin.name, origin.template_name, self), name, self.engine)
            except TemplateDoesNotExist:
                continue
        return TemplateDoesNotExist(name, tried=tried)

    def reset(self):
        self.cache.clear()


class LangMiddleware:
    """Puts the session's website language where the template loader can see it."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        lang = request.session.get("ui_lang", "en")
        set_language(lang if lang in ("en", "hi") else "en")
        try:
            return self.get_response(request)
        finally:
            set_language("en")
