import time
from .widget import Widget, BGUI_DEFAULT, BGUI_NO_THEME, BGUI_CENTERED, BGUI_CENTERY
from .frame import Frame
from .label import Label


def _lerp_color(c1, c2, t):
    return [c1[i] + (c2[i] - c1[i]) * t for i in range(4)]


def _lerp_val(v1, v2, t):
    return v1 + (v2 - v1) * t


class FrameButton(Widget):
    """A clickable frame-based button."""
    theme_section = 'FrameButton'
    theme_options = {
        'Color': None,
        'Font': '',
        'FontSize': 32,
        'TextColor': (0.78, 0.85, 0.89, 1.0),
        'BGColor1': (0.20, 0.23, 0.27, 0.9),
        'BGColor2': (0.23, 0.27, 0.31, 0.9),
        'BGColor3': (0.25, 0.29, 0.33, 0.9),
        'BGColor4': (0.25, 0.29, 0.33, 0.9),
        'BorderSize': 1,
        'BorderColor': (0.26, 0.59, 0.75, 1.0),
        'BorderRadius': 0,
        'GlowSize': 0,
        'GlowColor': (0, 0, 0, 0),
        'ShadowOffset': (0, 0),
        'ShadowColor': (0, 0, 0, 0),
        'HoverBGColor1': None,
        'HoverBGColor2': None,
        'HoverBGColor3': None,
        'HoverBGColor4': None,
        'HoverBorderColor': None,
        'HoverTextColor': None,
        'HoverGlowSize': None,
        'HoverGlowColor': None,
        'PressedBGColor1': None,
        'PressedBGColor2': None,
        'PressedBGColor3': None,
        'PressedBGColor4': None,
        'PressedBorderColor': None,
        'PressedTextColor': None,
        'TransitionSpeed': 12.0,
        'LabelSubTheme': '',
    }

    def __init__(self, parent, name=None, base_color=None, text="", font=None,
             pt_size=None, aspect=None, size=[1, 1], pos=[0, 0], sub_theme='', options=BGUI_DEFAULT,
             solid_color=False, border_radius=None, glow_size=None, glow_color=None,
             shadow_offset=None, shadow_color=None):
        """
        :param parent: the widget's parent
        :param name: the name of the widget
        :param base_color: the color of the button
        :param text: the text to display (this can be changed later via the text property)
        :param font: the font to use
        :param pt_size: the point size of the text to draw (defaults to 30 if None)
        :param aspect: constrain the widget size to a specified aspect ratio
        :param size: a tuple containing the width and height
        :param pos: a tuple containing the x and y position
        :param sub_theme: name of a sub_theme defined in the theme file (similar to CSS classes)
        :param solid_color: bool - if True, the button uses a solid color (no gradient)
        :param options: various other options
        """

        Widget.__init__(self, parent, name, aspect, size, pos, sub_theme, options)

        self.frame = Frame(self, size=[1, 1], pos=[0, 0], options=BGUI_NO_THEME)

        effective_font = font if font else (self.theme['Font'] or None)
        effective_size = pt_size if pt_size else self.theme['FontSize']
        label_sub_theme = self.theme['LabelSubTheme']

        # Create label centered both horizontally and vertically
        self.label = Label(self, text=text, font=effective_font, pt_size=effective_size, pos=[0.5, 0.5],
                           color=self.theme['TextColor'] if not label_sub_theme else None,
                           sub_theme=label_sub_theme, options=BGUI_DEFAULT,
                           center_text=True, center_text_vertically=True)

        self.solid_color = solid_color
        self._explicit_base_color = base_color is not None
        if not base_color:
            base_color = self.theme.get('BGColor1', (0.4, 0.4, 0.4, 1))

        self.base_color = list(base_color)
        self.frame.border = self.theme['BorderSize']
        self.frame.border_color = list(self.theme['BorderColor'])
        self.frame.border_radius = border_radius if border_radius is not None else self.theme['BorderRadius']
        self.frame.glow_size = glow_size if glow_size is not None else self.theme['GlowSize']
        self.frame.glow_color = list(glow_color if glow_color is not None else self.theme['GlowColor'])
        self.frame.shadow_offset = shadow_offset if shadow_offset is not None else self.theme['ShadowOffset']
        self.frame.shadow_color = list(shadow_color if shadow_color is not None else self.theme['ShadowColor'])

        # State colors
        self.normal_border_color = list(self.frame.border_color)
        self.normal_text_color = list(self.label.color)
        self.normal_glow_size = float(self.frame.glow_size or 0)
        self.normal_glow_color = list(self.frame.glow_color)

        self.hover_border_color = list(self.theme['HoverBorderColor']) if self.theme['HoverBorderColor'] else None
        self.hover_text_color = list(self.theme['HoverTextColor']) if self.theme['HoverTextColor'] else None
        self.hover_glow_size = self.theme['HoverGlowSize']
        self.hover_glow_color = list(self.theme['HoverGlowColor']) if self.theme['HoverGlowColor'] else None

        self.pressed_border_color = list(self.theme['PressedBorderColor']) if self.theme['PressedBorderColor'] else None
        self.pressed_text_color = list(self.theme['PressedTextColor']) if self.theme['PressedTextColor'] else None

        self.transition_speed = float(self.theme['TransitionSpeed'])
        self._hover_t = 0.0
        self._press_t = 0.0
        self._is_hovered = False
        self._is_pressed = False
        self._last_time = time.time()

        self._update_colors()

    @property
    def border_radius(self):
        return self.frame.border_radius

    @border_radius.setter
    def border_radius(self, value):
        self.frame.border_radius = value

    @property
    def glow_size(self):
        return self.normal_glow_size

    @glow_size.setter
    def glow_size(self, value):
        self.normal_glow_size = float(value)
        self.frame.glow_size = value

    @property
    def glow_color(self):
        return self.normal_glow_color

    @glow_color.setter
    def glow_color(self, value):
        self.normal_glow_color = list(value)
        self.frame.glow_color = list(value)

    @property
    def border_color(self):
        return self.normal_border_color

    @border_color.setter
    def border_color(self, value):
        self.normal_border_color = list(value)
        self.frame.border_color = list(value)

    def _compute_fallback_hover(self, colors):
        return [[min(c[0] + 0.1, 1.0), min(c[1] + 0.1, 1.0), min(c[2] + 0.1, 1.0), c[3]] for c in colors]

    def _compute_fallback_pressed(self, colors):
        return [[max(c[0] - 0.1, 0.0), max(c[1] - 0.1, 0.0), max(c[2] - 0.1, 0.0), c[3]] for c in colors]

    def _update_colors(self):
        if self._explicit_base_color:
            if self.solid_color:
                self.normal_colors = [list(self.base_color)] * 4
            else:
                self.light = [
                    min(self.base_color[0] + 0.15, 1.0),
                    min(self.base_color[1] + 0.15, 1.0),
                    min(self.base_color[2] + 0.15, 1.0),
                    self.base_color[3]
                ]
                self.dark = [
                    max(self.base_color[0] - 0.15, 0.0),
                    max(self.base_color[1] - 0.15, 0.0),
                    max(self.base_color[2] - 0.15, 0.0),
                    self.base_color[3]
                ]
                self.normal_colors = [self.dark, self.dark, self.light, self.light]
            self.hover_colors = self._compute_fallback_hover(self.normal_colors)
            self.pressed_colors = self._compute_fallback_pressed(self.normal_colors)
        else:
            if self.solid_color:
                self.normal_colors = [list(self.base_color)] * 4
            else:
                self.normal_colors = [
                    list(self.theme['BGColor1']),
                    list(self.theme['BGColor2']),
                    list(self.theme['BGColor3']),
                    list(self.theme['BGColor4']),
                ]

            if self.theme['HoverBGColor1'] is not None:
                self.hover_colors = [
                    list(self.theme['HoverBGColor1']),
                    list(self.theme['HoverBGColor2'] or self.theme['HoverBGColor1']),
                    list(self.theme['HoverBGColor3'] or self.theme['HoverBGColor1']),
                    list(self.theme['HoverBGColor4'] or self.theme['HoverBGColor1']),
                ]
            else:
                self.hover_colors = self._compute_fallback_hover(self.normal_colors)

            if self.theme['PressedBGColor1'] is not None:
                self.pressed_colors = [
                    list(self.theme['PressedBGColor1']),
                    list(self.theme['PressedBGColor2'] or self.theme['PressedBGColor1']),
                    list(self.theme['PressedBGColor3'] or self.theme['PressedBGColor1']),
                    list(self.theme['PressedBGColor4'] or self.theme['PressedBGColor1']),
                ]
            else:
                self.pressed_colors = self._compute_fallback_pressed(self.normal_colors)

        self.frame.colors = [c[:] for c in self.normal_colors]

    @property
    def text(self):
        return self.label.text

    @text.setter
    def text(self, value):
        self.label.text = value

    @property
    def color(self):
        return self.base_color

    @color.setter
    def color(self, value):
        self._explicit_base_color = True
        self.base_color = list(value)
        self._update_colors()

    def _handle_hover(self):
        self._is_hovered = True

    def _handle_active(self):
        self._is_hovered = True
        self._is_pressed = True

    def _apply_interpolated_state(self):
        now = time.time()
        dt = min(now - self._last_time, 0.1)
        self._last_time = now

        step = min(1.0, dt * self.transition_speed)
        target_hover = 1.0 if self._is_hovered else 0.0
        target_press = 1.0 if self._is_pressed else 0.0

        self._hover_t += (target_hover - self._hover_t) * step
        self._press_t += (target_press - self._press_t) * step

        # Blend normal -> hover -> pressed
        colors = [
            _lerp_color(self.normal_colors[i], self.hover_colors[i], self._hover_t)
            for i in range(4)
        ]
        if self._press_t > 0.001:
            colors = [
                _lerp_color(colors[i], self.pressed_colors[i], self._press_t)
                for i in range(4)
            ]
        self.frame.colors = colors

        # Border color
        b_col = self.normal_border_color
        if self.hover_border_color:
            b_col = _lerp_color(b_col, self.hover_border_color, self._hover_t)
        if self.pressed_border_color and self._press_t > 0.001:
            b_col = _lerp_color(b_col, self.pressed_border_color, self._press_t)
        self.frame.border_color = b_col

        # Text color
        t_col = self.normal_text_color
        if self.hover_text_color:
            t_col = _lerp_color(t_col, self.hover_text_color, self._hover_t)
        if self.pressed_text_color and self._press_t > 0.001:
            t_col = _lerp_color(t_col, self.pressed_text_color, self._press_t)
        self.label.color = t_col

        # Glow
        if self.hover_glow_size is not None:
            self.frame.glow_size = _lerp_val(self.normal_glow_size, float(self.hover_glow_size), self._hover_t)
        if self.hover_glow_color is not None:
            self.frame.glow_color = _lerp_color(self.normal_glow_color, self.hover_glow_color, self._hover_t)

    def _draw(self):
        """Draw the button"""
        self._apply_interpolated_state()

        # Draw the children
        Widget._draw(self)

        # Reset per-frame input flags (updated again on next mouse event if still hovered/pressed)
        self._is_hovered = False
        self._is_pressed = False
