# This file handles differences between BGL and PyOpenGL, and provides various
# utility functions for OpenGL

try:
	from bgl import *
	USING_BGL = True
except ImportError:
	from OpenGL.GL import *
	from OpenGL.GLU import *
	from PyQt4 import QtOpenGL  # Make sure we have PyQt4 available, otherwise PyOpenGL is too slow
	USING_BGL = False


if USING_BGL:
	# The following line is to make ReadTheDocs happy
	from bgl import glGenTextures, glDeleteTextures, glGetIntegerv, GL_NEAREST, GL_LINEAR

	_glGenTextures = glGenTextures
	def glGenTextures(n, textures=None):
		id_buf = Buffer(GL_INT, n)
		_glGenTextures(n, id_buf)

		if textures:
			textures.extend(id_buf.to_list())

		return id_buf.to_list()[0] if n == 1 else id_buf.to_list()


	_glDeleteTextures = glDeleteTextures
	def glDeleteTextures(textures):
		n = len(textures)
		id_buf = Buffer(GL_INT, n, textures)
		_glDeleteTextures(n, id_buf)


	_glGetIntegerv = glGetIntegerv
	def glGetIntegerv(pname):
		# Only used for GL_VIEWPORT right now, so assume we want a size 4 Buffer
		buf = Buffer(GL_INT, 4)
		_glGetIntegerv(pname, buf)
		return buf.to_list()

else:
	# The following line is to make ReadTheDocs happy
	from OpenGL.GL import glTexImage2D, GL_NEAREST, GL_LINEAR

import math

def get_rounded_rect_vertices(x, y, w, h, radius, segments=8):
	"""Return (vx, vy, u, v) vertices for a rounded rectangle in CCW order."""
	r = max(0.0, min(float(radius), w * 0.5, h * 0.5))
	if r <= 0.0 or w <= 0.0 or h <= 0.0:
		return [
			(x, y, 0.0, 0.0),
			(x + w, y, 1.0, 0.0),
			(x + w, y + h, 1.0, 1.0),
			(x, y + h, 0.0, 1.0),
		]

	# Corners: bottom-left, bottom-right, top-right, top-left
	corners = [
		(x + r, y + r, math.pi, 1.5 * math.pi),
		(x + w - r, y + r, 1.5 * math.pi, 2.0 * math.pi),
		(x + w - r, y + h - r, 0.0, 0.5 * math.pi),
		(x + r, y + h - r, 0.5 * math.pi, math.pi),
	]
	verts = []
	for cx, cy, start_a, end_a in corners:
		for i in range(segments + 1):
			t = i / segments
			angle = start_a + (end_a - start_a) * t
			vx = cx + math.cos(angle) * r
			vy = cy + math.sin(angle) * r
			u = (vx - x) / w
			v = (vy - y) / h
			verts.append((vx, vy, u, v))
	return verts


def bilinear_color(u, v, colors):
	"""Bilinearly interpolate 4 corner colors: [bl, br, tr, tl]."""
	c0, c1, c2, c3 = colors[0], colors[1], colors[2], colors[3]
	return (
		(1 - u) * (1 - v) * c0[0] + u * (1 - v) * c1[0] + u * v * c2[0] + (1 - u) * v * c3[0],
		(1 - u) * (1 - v) * c0[1] + u * (1 - v) * c1[1] + u * v * c2[1] + (1 - u) * v * c3[1],
		(1 - u) * (1 - v) * c0[2] + u * (1 - v) * c1[2] + u * v * c2[2] + (1 - u) * v * c3[2],
		(1 - u) * (1 - v) * c0[3] + u * (1 - v) * c1[3] + u * v * c2[3] + (1 - u) * v * c3[3],
	)


def draw_quad(position, size, color):
	"""Desenha um quadrado preenchido com a cor especificada"""
	glEnable(GL_BLEND)
	glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
	
	glBegin(GL_QUADS)
	glColor4f(*color)
	glVertex2f(position[0], position[1])
	glVertex2f(position[0] + size[0], position[1])
	glVertex2f(position[0] + size[0], position[1] + size[1])
	glVertex2f(position[0], position[1] + size[1])
	glEnd()
	
	glDisable(GL_BLEND)

def draw_texture(position, size, texture_id, color=(1, 1, 1, 1)):
	"""Desenha uma textura na posição e tamanho especificados"""
	glEnable(GL_BLEND)
	glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
	glEnable(GL_TEXTURE_2D)
	
	glBindTexture(GL_TEXTURE_2D, texture_id)
	glColor4f(*color)
	
	glBegin(GL_QUADS)
	glTexCoord2f(0, 0)
	glVertex2f(position[0], position[1])
	glTexCoord2f(1, 0)
	glVertex2f(position[0] + size[0], position[1])
	glTexCoord2f(1, 1)
	glVertex2f(position[0] + size[0], position[1] + size[1])
	glTexCoord2f(0, 1)
	glVertex2f(position[0], position[1] + size[1])
	glEnd()
	
	glDisable(GL_TEXTURE_2D)
	glDisable(GL_BLEND)

