"""Presentations: a sequence of saved views (graph state + camera + a note) to
step through, with morphing between them (Kumu presentations, guided tours).

    addSlide("Departments by color")     the current graph and view as a slide
    showSlide(0)                          go to a slide (animated)
    slides(); removeSlide(2); moveSlide(2, 0)

The View menu's Presentation mode adds slides with the current camera and
steps through them with the arrow keys.
"""
from .model import GuessError


def install(session):
    view = session.view
    g = session.graph
    view.slides = []

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def announce(index=None):
        session.emit({"type": "slides", "slides": [{"note": s["note"]} for s in view.slides],
                      "index": index})

    @cmd
    def addSlide(note="", camera=None, at=None):
        """Save the current graph (as a state) and view as a slide. Returns the
        slide's index.

        Arguments:
            note    the slide's note
            camera  the view as [x, y, zoom] (filled in by the page)
            at      insert the slide at this index (default: at the end)"""
        from .states import Snapshot
        key = f"slide:{len(view.slides) + 1}:{id(object())}"
        g.states[key] = Snapshot(g)
        slide = {"state": key, "note": str(note), "camera": list(camera) if camera else None}
        if at is None:
            view.slides.append(slide)
        else:
            view.slides.insert(int(at), slide)
        view.changed()
        announce(view.slides.index(slide))
        return len(view.slides) - 1 if at is None else int(at)

    @cmd
    def showSlide(index, duration=1200):
        """Morph the graph to a slide's state and move the camera to its view.

        Arguments:
            index     the slide's index, from 0
            duration  how long the morph takes, in milliseconds"""
        k = int(index)
        if not 0 <= k < len(view.slides):
            raise GuessError(f"no slide {k} (there are {len(view.slides)})")
        s = view.slides[k]
        if s["state"] in g.states:
            session.system["morph"][0](s["state"], int(duration))
        if s["camera"]:
            session.emit({"type": "camera", "camera": s["camera"], "ms": int(duration)})
        announce(k)

    @cmd
    def slides():
        """The slides' notes, in order."""
        return [s["note"] for s in view.slides]

    @cmd
    def removeSlide(index):
        """Delete a slide.

        Arguments:
            index  the slide's index, from 0"""
        k = int(index)
        if not 0 <= k < len(view.slides):
            raise GuessError(f"no slide {k}")
        s = view.slides.pop(k)
        g.states.pop(s["state"], None)
        view.changed()
        announce(min(k, len(view.slides) - 1) if view.slides else None)

    @cmd
    def moveSlide(index, to):
        """Move a slide to another position.

        Arguments:
            index  the slide's index, from 0
            to     its new index"""
        s = view.slides.pop(int(index))
        view.slides.insert(int(to), s)
        view.changed()
        announce(int(to))

    @cmd
    def noteSlide(index, note):
        """Change a slide's note.

        Arguments:
            index  the slide's index, from 0
            note   the new note"""
        view.slides[int(index)]["note"] = str(note)
        view.changed()
        announce(int(index))
