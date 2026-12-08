# bge_utils.py
# Standard BGUI and utility imports
from .widget import Widget, BGUI_MOUSE_NONE, BGUI_MOUSE_CLICK, BGUI_MOUSE_RELEASE, BGUI_MOUSE_ACTIVE, BGUI_NO_NORMALIZE, BGUI_NO_THEME
from .text.blf import BlfTextLibrary
from .theme import Theme
import collections
import bgui
import os
import time
import weakref

from Range import logic as _range_logic, events as _range_events, render as _range_render

def get_screen_info():
    """
    Retorna informações sobre a tela atual.
    :return: Uma tupla contendo (largura, altura) da janela em pixels
    """
    try:
        from Range import render
        return (render.getWindowWidth(), render.getWindowHeight())
    except Exception as e:
        print(f"Erro ao obter informações da tela: {e}")
        return (800, 600)

def flatten_status_list(lst):
    """Achata listas aninhadas de qualquer profundidade em uma lista plana."""
    result = []
    for item in lst:
        if isinstance(item, list):
            result.extend(flatten_status_list(item))
        else:
            result.append(item)
    return result

class Layout(Widget):
    """The base layout class to be used with the BGESystem"""

    def __init__(self, sys, data):
        """
        :param sys: The BGUI system
        :param data: User data
        """
        super().__init__(sys, size=[1, 1])
        self.data = data

    def update(self):
        """A function that is called by the system to update the widget (subclasses should override this)"""
        pass


class System(Widget):
    """
    Sistema BGUI unificado para uso com a Range Engine.
    Gerencia elementos de UI, renderização e integrações específicas da Range.
    """
    normalize_text = True

    def __init__(self, theme_name=None):
        self.logic = _range_logic
        self.events = _range_events
        self._render_mod = _range_render

        # Caminho do tema
        if theme_name is None:
            theme_name = "default"
        
        theme_path = self.logic.expandPath(f"//bgui/themes/{theme_name}")
        if not os.path.exists(theme_path):
            print(f"BGUI WARNING: Theme '{theme_name}' not found. Using default theme at '//bgui/themes/default'.")
            theme_path = self.logic.expandPath("//bgui/themes/default")

        # Viewport
        view = self._render_mod.getWindowWidth(), self._render_mod.getWindowHeight()
        self.textlib = BlfTextLibrary()
        self._system = weakref.ref(self)
        self.theme = Theme(theme_path)
        Widget.__init__(self, None, "<System>", size=[view[0], view[1]], pos=[0, 0], options=BGUI_NO_NORMALIZE|BGUI_NO_THEME)
        self._focused_widget = weakref.ref(self)
        self.lock_focus = False
        self.mouse = self.logic.mouse
        self._held_keys = {}
        self.key_repeat_delay = 0.40
        self.key_repeat_interval = 0.04
        self._modifier_keys = {
            getattr(self.events, name)
            for name in (
                'LEFTSHIFTKEY', 'RIGHTSHIFTKEY',
                'LEFTCTRLKEY', 'RIGHTCTRLKEY',
                'LEFTALTKEY', 'RIGHTALTKEY',
                'CAPSLOCKKEY',
            )
            if hasattr(self.events, name)
        }
        self.layout = None
        self.overlays = collections.OrderedDict()
        self.main_frame = bgui.Frame(self, "main_frame", border=0)
        self.main_frame.colors = [(0, 0, 0, 0) for _ in range(4)]
        self.elements = {}

        # Callback de renderização pós-draw
        try:
            current_scene = self.logic.getCurrentScene()
            if current_scene:
                current_scene.post_draw.append(self._render)
            else:
                print("BGUI ERROR: Could not get current scene to add post_draw callback.")
        except Exception as e:
            print(f"BGUI ERROR: Failed to add post_draw callback: {e}")

    @property
    def focused_widget(self):
        return self._focused_widget()

    @focused_widget.setter
    def focused_widget(self, value):
        prev = self._focused_widget()
        self._focused_widget = weakref.ref(value)
        if prev is not None and prev is not value and hasattr(prev, 'deactivate'):
            prev.deactivate()

    def update_mouse(self, pos, click_state=BGUI_MOUSE_NONE):
        self.cursor_pos = pos
        Widget._handle_mouse(self, pos, click_state)

    def update_keyboard(self, key, is_shifted):
        if self.focused_widget and self.focused_widget is not self:
            self.focused_widget._handle_key(key, is_shifted)
        else:
            Widget._handle_key(self, key, is_shifted)

    def _attach_widget(self, widget):
        if widget == self:
            return
        Widget._attach_widget(self, widget)

    def render(self):
        from .gl_utils import (
            glGetIntegerv, GL_VIEWPORT, glPushAttrib, GL_ALL_ATTRIB_BITS,
            glDisable, GL_DEPTH_TEST, GL_LIGHTING, glBindTexture, GL_TEXTURE_2D,
            glShadeModel, GL_SMOOTH, glMatrixMode, GL_TEXTURE, GL_PROJECTION,
            glPushMatrix, glLoadIdentity, gluOrtho2D, GL_MODELVIEW, glPopMatrix, glPopAttrib
        )

        view = glGetIntegerv(GL_VIEWPORT)
        if self.size != [view[2], view[3]]:
            self.size = [view[2], view[3]]

        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glBindTexture(GL_TEXTURE_2D, 0)
        glShadeModel(GL_SMOOTH)

        glMatrixMode(GL_TEXTURE)
        glPushMatrix()
        glLoadIdentity()
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluOrtho2D(0, view[2], 0, view[3])
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        Widget._update_anims(self)
        Widget._draw(self)

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_TEXTURE)
        glPopMatrix()
        glPopAttrib()

    def _render(self):
        try:
            self.render()
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                if hasattr(self, 'logic') and self.logic:
                    current_scene = self.logic.getCurrentScene()
                    if current_scene and self._render in current_scene.post_draw:
                        current_scene.post_draw.remove(self._render)
            except Exception as e_rem:
                print(f"BGUI Error: Could not remove _render from post_draw during exception handling: {e_rem}")

        for widget in self.elements.values():
            if hasattr(widget, '_mouse_over'):
                widget._mouse_over = widget._is_inside(self.cursor_pos)

    def run(self):
        win_w = self._render_mod.getWindowWidth()
        win_h = self._render_mod.getWindowHeight()

        # Mouse (Range SCA_PythonMouse + SCA_InputEvent)
        mouse_obj = self.mouse
        pos = [mouse_obj.position[0] * win_w, win_h - (win_h * mouse_obj.position[1])]
        mouse_state = BGUI_MOUSE_NONE

        if self.events.LEFTMOUSE in mouse_obj.inputs:
            left_ev = mouse_obj.inputs[self.events.LEFTMOUSE]
            if left_ev.activated:
                mouse_state = BGUI_MOUSE_CLICK
            elif left_ev.released:
                mouse_state = BGUI_MOUSE_RELEASE
            elif left_ev.active:
                mouse_state = BGUI_MOUSE_ACTIVE

        self.update_mouse(pos, mouse_state)

        # Keyboard (Range SCA_PythonKeyboard + Range.events + OS-style key repeat)
        now = time.time()
        key_events = self.logic.keyboard.inputs
        is_shifted = any(
            key_events[k].active
            for k in (self.events.LEFTSHIFTKEY, self.events.RIGHTSHIFTKEY)
            if k in key_events
        )
        for key, inp in key_events.items():
            if key in self._modifier_keys:
                continue
            if inp.activated:
                self.update_keyboard(key, is_shifted)
                self._held_keys[key] = now + self.key_repeat_delay
            elif inp.active and key in self._held_keys:
                if now >= self._held_keys[key]:
                    self.update_keyboard(key, is_shifted)
                    self._held_keys[key] = now + self.key_repeat_interval
            elif key in self._held_keys:
                del self._held_keys[key]

        # Drop keys no longer present in keyboard.inputs
        for key in list(self._held_keys):
            if key not in key_events or not key_events[key].active:
                del self._held_keys[key]

    # Métodos de gerenciamento de elementos
    def add_element(self, element_class, name, **kwargs):
        parent = kwargs.pop('parent', self.main_frame)
        widget = element_class(parent, name, **kwargs)
        self.elements[name] = widget
        return widget

    def get_element(self, name):
        return self.elements.get(name)

    def remove_element(self, name):
        if name in self.elements:
            element = self.elements[name]
            if element.parent:
                try:
                    element.parent.remove_widget(element)
                except Exception as e:
                    print(f"BGUI Error: Failed to remove widget {name} from parent: {e}")
            del self.elements[name]

    def load_layout(self, layout, data=None):
        if self.layout:
            self._remove_widget(self.layout)
        # Aqui você pode adicionar lógica para carregar layouts, se necessário

    def cleanup(self):
        current_scene = self.logic.getCurrentScene()
        if current_scene and self._render in current_scene.post_draw:
            current_scene.post_draw.remove(self._render)
        self.elements.clear()
        self.overlays.clear()
        self.layout = None
