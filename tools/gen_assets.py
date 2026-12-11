# Rigenera TUTTI gli asset grafici e src/art_layout.h  (python3 gen_assets.py)
from art_common import *
import art_scene, art_snake, art_fg, art_ui

def main():
    art_scene.make_sky(); art_scene.make_clouds()
    art_scene.make_fog('fog_far', 230, 31, 4, 2, (96, 114, 150), 130, 0.38)
    art_scene.make_fog('fog_near', 150, 57, 5, 2, (74, 90, 124), 150, 0.42)
    art_scene.make_castle()
    art_snake.make_snake(); art_snake.make_rune()
    art_fg.make_foreground(); art_fg.make_flames_and_glows(); art_fg.make_vignette_shade()
    art_ui.make_title(); art_ui.make_buttons(); art_ui.make_hint(); art_ui.make_version(); art_ui.make_frame()
    import gen_sfx; gen_sfx.make_all()
    hdr = os.path.join(HERE, '..', 'src', 'art_layout.h')
    L = ['/* GENERATO da tools/gen_assets.py - non modificare a mano */', '#ifndef ART_LAYOUT_H', '#define ART_LAYOUT_H', '']
    L.append('#define ART_MOON_X %d\n#define ART_MOON_Y %d' % MOON)
    L.append('#define ART_SNAKE_FRAMES %d\n#define ART_SNAKE_W %d\n#define ART_SNAKE_H %d' % (art_snake.SF, art_snake.SW, art_snake.SHT))
    L.append('#define ART_SNAKE_X 40\n#define ART_SNAKE_Y 196')
    L.append('#define ART_RUNE_X 20\n#define ART_RUNE_Y 418')
    L.append('#define ART_CANDLE_COUNT %d' % len(art_fg.CANDLES))
    L.append('static const int ART_CANDLES[][2] = {%s};' % ', '.join('{%d, %d}' % c for c in art_fg.CANDLES))
    L.append('#define ART_WINDOW_COUNT %d' % len(art_scene.LIT_WINDOWS))
    L.append('static const int ART_WINDOWS[][2] = {%s};' % ', '.join('{%d, %d}' % c for c in art_scene.LIT_WINDOWS))
    L.append('#define ART_TITLE_W %d\n#define ART_TITLE_H %d' % (art_ui.TITLE_W, art_ui.TITLE_H))
    L.append('#define ART_BTN_W %d\n#define ART_BTN_H %d' % (art_ui.BW, art_ui.BH))
    L += ['', '#endif', '']
    open(hdr, 'w').write('\n'.join(L))
main()
