from .gl_utils import *
from .widget import Widget, BGUI_DEFAULT


class Frame(Widget):
	"""Frame for storing other widgets"""
	theme_section = 'Frame'
	theme_options = {
				'Color1': (0, 0, 0, 0),
				'Color2': (0, 0, 0, 0),
				'Color3': (0, 0, 0, 0),
				'Color4': (0, 0, 0, 0),
				'BorderSize': 0,
				'BorderColor': (0, 0, 0, 1),
				'BorderRadius': 0,
				'GlowSize': 0,
				'GlowColor': (0, 0, 0, 0),
				'ShadowOffset': (0, 0),
				'ShadowColor': (0, 0, 0, 0),
				}

	def __init__(self, parent, name=None, border=None, aspect=None, size=[1, 1], pos=[0, 0],
				sub_theme='', options=BGUI_DEFAULT, border_radius=None, glow_size=None,
				glow_color=None, shadow_offset=None, shadow_color=None):
		"""
		:param parent: the widget's parent
		:param name: the name of the widget
		:param border: the size of the border around the frame (0 for no border)
		:param aspect: constrain the widget size to a specified aspect ratio
		:param size: a tuple containing the width and height
		:param pos: a tuple containing the x and y position
		:param sub_theme: name of a sub_theme defined in the theme file (similar to CSS classes)
		:param options: various other options
		:param border_radius: corner radius in pixels (0 for sharp corners)
		:param glow_size: outer glow spread in pixels (0 for no glow)
		:param glow_color: RGBA color of the outer glow
		:param shadow_offset: (dx, dy) pixel offset of the drop shadow
		:param shadow_color: RGBA color of the drop shadow

		"""

		Widget.__init__(self, parent, name, aspect, size, pos, sub_theme, options)

		#: The colors for the four corners of the frame.
		self.colors = [
				self.theme['Color1'],
				self.theme['Color2'],
				self.theme['Color3'],
				self.theme['Color4']
				]

		#: The color of the border around the frame.
		self.border_color = self.theme['BorderColor']

		#: The size of the border around the frame.
		if border is not None:
			self.border = border
		else:
			self.border = self.theme['BorderSize']

		self.border_radius = border_radius if border_radius is not None else self.theme['BorderRadius']
		self.glow_size = glow_size if glow_size is not None else self.theme['GlowSize']
		self.glow_color = glow_color if glow_color is not None else self.theme['GlowColor']
		self.shadow_offset = shadow_offset if shadow_offset is not None else self.theme['ShadowOffset']
		self.shadow_color = shadow_color if shadow_color is not None else self.theme['ShadowColor']

	def _draw_filled_shape(self, x, y, w, h, radius, colors):
		if radius <= 0:
			glBegin(GL_QUADS)
			pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
			for i in range(4):
				glColor4f(*colors[i])
				glVertex2f(pts[i][0], pts[i][1])
			glEnd()
			return

		verts = get_rounded_rect_vertices(x, y, w, h, radius)
		cx, cy = x + w * 0.5, y + h * 0.5
		glBegin(GL_TRIANGLE_FAN)
		glColor4f(*bilinear_color(0.5, 0.5, colors))
		glVertex2f(cx, cy)
		for vx, vy, u, v in verts:
			glColor4f(*bilinear_color(u, v, colors))
			glVertex2f(vx, vy)
		# Close the fan
		vx0, vy0, u0, v0 = verts[0]
		glColor4f(*bilinear_color(u0, v0, colors))
		glVertex2f(vx0, vy0)
		glEnd()

	def _draw_outline_shape(self, x, y, w, h, radius, color, line_width):
		glColor4f(*color)
		glLineWidth(line_width)
		glEnable(GL_LINE_SMOOTH)
		glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)

		if radius <= 0:
			glBegin(GL_LINE_LOOP)
			glVertex2f(x, y)
			glVertex2f(x + w, y)
			glVertex2f(x + w, y + h)
			glVertex2f(x, y + h)
			glEnd()
		else:
			verts = get_rounded_rect_vertices(x, y, w, h, radius)
			glBegin(GL_LINE_LOOP)
			for vx, vy, _, _ in verts:
				glVertex2f(vx, vy)
			glEnd()

		glDisable(GL_LINE_SMOOTH)
		glLineWidth(1.0)

	def _draw(self):
		"""Draw the frame"""
		x, y = self.gl_position[0][0], self.gl_position[0][1]
		w = self.gl_position[2][0] - x
		h = self.gl_position[2][1] - y
		radius = float(self.border_radius or 0)

		# Enable alpha blending
		glEnable(GL_BLEND)
		glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

		# Draw drop shadow if configured
		if self.shadow_color and len(self.shadow_color) >= 4 and self.shadow_color[3] > 0:
			dx, dy = self.shadow_offset
			sc = tuple(self.shadow_color)
			self._draw_filled_shape(x + dx, y + dy, w, h, radius, [sc, sc, sc, sc])

		# Draw outer glow layers if configured
		if self.glow_size and self.glow_size > 0 and self.glow_color and self.glow_color[3] > 0:
			layers = 4
			base_a = self.glow_color[3]
			for layer in range(layers, 0, -1):
				t = layer / layers
				expand = self.glow_size * t
				alpha = base_a * (1.0 - t * 0.85) / layers * 1.8
				gc = (self.glow_color[0], self.glow_color[1], self.glow_color[2], alpha)
				self._draw_filled_shape(
					x - expand, y - expand, w + expand * 2, h + expand * 2,
					radius + expand if radius > 0 else 0,
					[gc, gc, gc, gc]
				)

		# Enable polygon offset for main fill
		glEnable(GL_POLYGON_OFFSET_FILL)
		glPolygonOffset(1.0, 1.0)

		self._draw_filled_shape(x, y, w, h, radius, self.colors)

		glDisable(GL_POLYGON_OFFSET_FILL)

		# Draw an outline
		if self.border > 0:
			self._draw_outline_shape(x, y, w, h, radius, self.border_color, self.border)

		Widget._draw(self)
