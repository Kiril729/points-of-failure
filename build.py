"""Build the game page and the film page.

    python3 build.py

index.html       page.src.html with engine.js inlined (the page that is published)
film/film.html   the same page plus one line that exposes internals as window.__g for the film scripts
"""
import os

here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'page.src.html'), encoding='utf-8').read()
eng = open(os.path.join(here, 'engine.js'), encoding='utf-8').read()
page = src.replace('/*ENGINE*/', eng)
open(os.path.join(here, 'index.html'), 'w', encoding='utf-8').write(page)

hook = 'const hot = window.claude?.hot;'
assert page.count(hook) == 1
film = page.replace(hook, 'window.__g = { view, replay, setPlay, setView, drawPanel, evalC, LV, S, R, go, SIM, render };\n' + hook)
open(os.path.join(here, 'film', 'film.html'), 'w', encoding='utf-8').write(film)
print('built index.html and film/film.html')
