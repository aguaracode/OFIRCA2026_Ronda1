# ==========================================
# PROYECTO: UAIBOT - Ronda 1
# EQUIPO: Aguara Code
# COLEGIO: Escuela Tecnica N°1 Dr. Juan Ramon Vidal
# ==========================================

# -*- coding: utf-8 -*-
import os
import math
import random
import pygame
import sys

# --- CONSTANTES Y VARIABLES GLOBALES ---

PANTALLA_ANCHO = 1180
PANTALLA_ALTO = 720
COLUMNAS = 12
FILAS = 8
TAMANO_CELDA = 64
GRILLA_OFFSET_X = 20
GRILLA_OFFSET_Y = 60
HUD_X = GRILLA_OFFSET_X + COLUMNAS * TAMANO_CELDA + 20
FPS = 60

COLOR_FONDO       = (28, 32, 42)
COLOR_CELDA       = (64, 72, 92)
COLOR_CELDA_BORDE = (40, 46, 60)
COLOR_SENDERO     = (240, 215, 90)
COLOR_MERENDERO   = (230, 130, 70)
COLOR_PARED       = (120, 72, 40)   # punto 5 / punto extra 1 Marrón: color de las celdas convertidas en pared } Punto5
COLOR_TEXTO       = (235, 235, 235)
COLOR_TEXTO_TENUE = (160, 165, 180)
COLOR_OK          = (90, 220, 130)
COLOR_PELIGRO = (230, 90, 90)  # punto extra 3 Rojo para el cartel de derrota, contraste con el verde de victoria (COLOR_OK)
COLOR_HUD_BG      = (38, 44, 58)

COOLDOWN_MS = 140

# Punto7. Paleta de colores vívidos/saturados para el confeti (incluye blanco como "chispa")
PALETA_CONFETI = [
    (255, 90, 90),    # rojo
    (255, 170, 60),   # naranja
    (255, 235, 80),   # amarillo
    (110, 230, 120),  # verde
    (90, 190, 255),   # celeste
    (170, 120, 255),  # violeta
    (255, 120, 200),  # rosa
    (255, 255, 255),  # blanco (chispa)
]

# Punto7. Parámetros de la animación de victoria
CANTIDAD_PARTICULAS_CONFETI = 140   # cantidad de partículas que se generan una sola vez
DURACION_FADE_MS = 600              # duración del fade-in del cartel (en milisegundos, tiempo real)

# --- FUNCIONES ---

def en_grilla(fila, columna):
    return 0 <= fila < FILAS and 0 <= columna < COLUMNAS


def celda_a_pixel(fila, columna):
    pixel_x = GRILLA_OFFSET_X + columna * TAMANO_CELDA
    pixel_y = GRILLA_OFFSET_Y + fila * TAMANO_CELDA
    return pixel_x, pixel_y

def mover_uaibot(estado, delta_fila, delta_columna, sonido_movimiento=None, sonido_ganar=None):
    fila_actual, columna_actual = estado["cursor"]
    nueva_fila = fila_actual + delta_fila #
    nueva_columna = columna_actual + delta_columna
    if not en_grilla(nueva_fila, nueva_columna):
        return
    # Punto5. Verifica si la celda destino es una pared marrón
    if (nueva_fila, nueva_columna) in estado["paredes"]:  #Punto4 Consulta el set de paredes 
        return  #Punto4 Si es pared, se cancela el movimiento: UAIBOT no puede atravesarla
    #Punto4 Verifica si la casilla ya fue recorrida anteriormente
    if (nueva_fila, nueva_columna) in estado["sendero"]: #Punto4 Si ya pasó por esa posición, cancela el movimiento
        return
    estado["sendero"].append((nueva_fila, nueva_columna)) #
    estado["cursor"] = (nueva_fila, nueva_columna)
    estado["pasos"] += 1 #Punto1. 2) al estado de los pasos, le informamos que cada que uaibot se mueva, se sumará un paso

    # Punto3. Reproduce el sonido de paso solo cuando el desplazamiento se concretó
    if sonido_movimiento is not None:  # Verifica que el sonido se haya cargado bien
        sonido_movimiento.play()  # Pygame lo asigna automáticamente a un canal libre

    if (nueva_fila, nueva_columna) == estado["merendero"]:
        # Punto7. Guard: sin esto, si en algún momento se llamara a mover_uaibot
        # más de una vez estando ya sobre el merendero, la animación (partículas
        # y cronómetro de fade-in) se reiniciaría en cada llamada. Con el guard,
        # se inicializa una única vez.
        if not estado["completado"]:
            estado["completado"] = True
            estado["particulas_confeti"] = crear_particulas_confeti()  # genera el confeti una sola vez
            estado["tiempo_completado"] = pygame.time.get_ticks()      # instante "cero" para el fade-in

            # Punto extra 5: reproduce el sonido de victoria UNA sola vez,
            # justo al detectar que UAIBOT llegó al merendero (mismo guard
            # de "completado" que usa sonido_perder para evitar duplicados)
            if sonido_ganar is not None:
                sonido_ganar.play()

#Punto2. 2) le decimos a la variable que tambien existe la imagen del merendero en el sistema 

def dibujar_grilla(pantalla, estado, fuente_chica, imagen_uaibot, imagen_merendero):
    celdas_sendero = set(estado["sendero"])

    for fila in range(FILAS):
        for columna in range(COLUMNAS):
            pixel_x, pixel_y = celda_a_pixel(fila, columna)
            rect_celda = pygame.Rect(pixel_x, pixel_y, TAMANO_CELDA, TAMANO_CELDA)
            color_celda = COLOR_CELDA
            # Punto5. Si la celda es una pared, se pinta de marrón con prioridad sobre el sendero
            if (fila, columna) in estado["paredes"]:
                color_celda = COLOR_PARED
            elif (fila, columna) in celdas_sendero:
                color_celda = COLOR_SENDERO
            pygame.draw.rect(pantalla, color_celda, rect_celda)
            pygame.draw.rect(pantalla, COLOR_CELDA_BORDE, rect_celda, 1)


    fila_merendero, columna_merendero = estado["merendero"]
    pixel_merendero_x, pixel_merendero_y = celda_a_pixel(fila_merendero, columna_merendero)
    pygame.draw.rect(pantalla, COLOR_MERENDERO,
                     (pixel_merendero_x + 6, pixel_merendero_y + 6,
                      TAMANO_CELDA - 12, TAMANO_CELDA - 12), 3)
    #Punto2 Calculamos el margen para centrar la imagen dentro de la celda                         
    margen_imagen = (TAMANO_CELDA - imagen_merendero.get_width()) // 2
    #Punto2 Dibujamos (blit) la imagen del merendero centrada en su celda
    pantalla.blit(imagen_merendero,
                  (pixel_merendero_x + margen_imagen, pixel_merendero_y + margen_imagen))

    texto_merendero = fuente_chica.render("MERENDERO", True, COLOR_TEXTO)
    pantalla.blit(texto_merendero,
                 (pixel_merendero_x + TAMANO_CELDA // 2 - texto_merendero.get_width() // 2,
                   pixel_merendero_y + TAMANO_CELDA - 16))

    mitad = TAMANO_CELDA // 2
    sendero = estado["sendero"]
    for indice in range(1, len(sendero)):
        origen_x, origen_y = celda_a_pixel(*sendero[indice - 1])
        destino_x, destino_y = celda_a_pixel(*sendero[indice])
        pygame.draw.line(pantalla, (255, 255, 255),
                         (origen_x + mitad, origen_y + mitad),
                         (destino_x + mitad, destino_y + mitad), 4)

    fila_cursor, columna_cursor = estado["cursor"]
    pixel_cursor_x, pixel_cursor_y = celda_a_pixel(fila_cursor, columna_cursor)
    pantalla.blit(imagen_uaibot, (pixel_cursor_x + 2, pixel_cursor_y + 2))


def dibujar_hud(pantalla, fuente_mediana, fuente_chica, estado):
    panel = pygame.Rect(HUD_X - 10, GRILLA_OFFSET_Y - 10,
                        PANTALLA_ANCHO - HUD_X, FILAS * TAMANO_CELDA + 20)
    pygame.draw.rect(pantalla, COLOR_HUD_BG, panel, border_radius=8)

    posicion_y = GRILLA_OFFSET_Y

    titulo_mision = fuente_mediana.render("Misión", True, COLOR_OK)
    pantalla.blit(titulo_mision, (HUD_X, posicion_y))
    posicion_y += titulo_mision.get_height() + 6

    lineas_mision = [
        "Acompaña a UAIBOT a dejar",
        "las donaciones en el merendero.",
    ]
    for linea in lineas_mision:
        texto_mision = fuente_chica.render(linea, True, COLOR_TEXTO)
        pantalla.blit(texto_mision, (HUD_X, posicion_y))
        posicion_y += texto_mision.get_height() + 2

    posicion_y += 18

    titulo_controles = fuente_mediana.render("Controles", True, COLOR_TEXTO)
    pantalla.blit(titulo_controles, (HUD_X, posicion_y))
    posicion_y += titulo_controles.get_height() + 10

 # Punto6. Agregamos "R" a la lista de controles para que el jugador sepa
    # que puede reiniciar el nivel en cualquier momento (incluso al ganar).
    # Punto7. Sumamos una línea aclarando explícitamente que R también
    # reinicia (y por lo tanto borra) la animación de victoria.

    instrucciones = [
        "Flechas: Movimiento UAIBOT",
        "R      : Reiniciar Nivel",
        "ESC    : Salir",
    ]
    for linea in instrucciones:
        texto_linea = fuente_chica.render(linea, True, COLOR_TEXTO_TENUE)
        pantalla.blit(texto_linea, (HUD_X, posicion_y))
        posicion_y += texto_linea.get_height() + 4

    # Punto1. 3) agregamos en el juego el titulo que indique los pasos que el uaibot da para llegar al merendero. 

    titulo_pasos = fuente_mediana.render("Pasos", True, COLOR_OK)
    pantalla.blit(titulo_pasos, (HUD_X, posicion_y))
    posicion_y += titulo_pasos.get_height() + 5
    texto_pasos = fuente_chica.render (f"Total: {estado['pasos']}", True, COLOR_TEXTO)
    pantalla.blit(texto_pasos, (HUD_X, posicion_y))

    #----------------------------------------------------------------------------------------


# Punto7. ---------- FUNCIONES NUEVAS DE LA ANIMACIÓN DE VICTORIA ----------

def crear_particulas_confeti():
    """Genera UNA VEZ la lista de partículas de confeti. Cada partícula es
    un diccionario independiente con posición, velocidades, color, tamaño,
    ángulo y una fase de brillo propia (para que el centelleo no se vea
    sincronizado entre partículas)."""
    particulas = []
    for _ in range(CANTIDAD_PARTICULAS_CONFETI):
        color_base = random.choice(PALETA_CONFETI)  # color vívido tomado al azar de la paleta
        particula = {
            "x": random.uniform(0, PANTALLA_ANCHO),            # posición horizontal inicial
            "y": random.uniform(-PANTALLA_ALTO, 0),            # arranca arriba de la pantalla, escalonada
            "vel_caida": random.uniform(2.0, 5.5),             # píxeles que cae por frame
            "vel_horizontal": random.uniform(-1.5, 1.5),       # leve vaivén horizontal (viento)
            "color": color_base,                               # color base, sin aclarar todavía
            "tamano": random.randint(4, 9),                    # lado del cuadradito en píxeles
            "angulo": random.uniform(0, 360),                  # ángulo de rotación inicial
            "vel_angular": random.uniform(-6.0, 6.0),          # grados que rota por frame
            "fase_brillo": random.uniform(0, 2 * math.pi),     # desfasa el centelleo entre partículas
            "vel_centelleo": random.uniform(0.004, 0.009),     # qué tan rápido centellea (según tiempo real)
        }
        particulas.append(particula)
    return particulas


def actualizar_particulas_confeti(estado):
    """Mueve cada partícula según su velocidad de caída y horizontal, y la
    rota según su velocidad angular. Si sale de la pantalla por abajo, se
    recicla arriba en una nueva posición horizontal aleatoria, para que la
    lluvia de confeti sea continua mientras dure la victoria."""
    for particula in estado["particulas_confeti"]:
        particula["y"] += particula["vel_caida"]                              # cae
        particula["x"] += particula["vel_horizontal"]                        # se mece lateralmente
        particula["angulo"] = (particula["angulo"] + particula["vel_angular"]) % 360  # rota

        if particula["y"] > PANTALLA_ALTO + 10:            # si salió por abajo de la pantalla
            particula["y"] = random.uniform(-40, -10)       # se recicla arriba...
            particula["x"] = random.uniform(0, PANTALLA_ANCHO)  # ...en una columna nueva


def aclarar_color(color, factor):
    """Mezcla un color RGB con blanco según 'factor' (0.0 = color original,
    1.0 = blanco puro). Se usa para el efecto de centelleo del confeti."""
    factor = max(0.0, min(1.0, factor))  # aseguramos que quede entre 0 y 1
    r, g, b = color
    r_claro = int(r + (255 - r) * factor)
    g_claro = int(g + (255 - g) * factor)
    b_claro = int(b + (255 - b) * factor)
    return (r_claro, g_claro, b_claro)


def dibujar_particulas_confeti(pantalla, estado, tiempo):
    """Dibuja todas las partículas de confeti. Por cada una: primero un halo
    semitransparente (más grande que la partícula) para simular resplandor,
    y encima el cuadradito de color, aclarado según su brillo actual y
    rotado según su ángulo."""
    for particula in estado["particulas_confeti"]:
        # Brillo independiente por partícula: usa tiempo real + su propia fase
        brillo = abs(math.sin(tiempo * particula["vel_centelleo"] + particula["fase_brillo"]))

        # --- Halo (resplandor) ---
        radio_halo = particula["tamano"] * 1.8
        superficie_halo = pygame.Surface((int(radio_halo * 2), int(radio_halo * 2)), pygame.SRCALPHA)
        alpha_halo = int(110 * brillo)  # el halo también centellea
        pygame.draw.circle(superficie_halo, (255, 255, 255, alpha_halo),
                           (int(radio_halo), int(radio_halo)), int(radio_halo))
        pantalla.blit(superficie_halo, (particula["x"] - radio_halo, particula["y"] - radio_halo))

        # --- Cuadradito de confeti, aclarado y rotado ---
        color_centelleante = aclarar_color(particula["color"], brillo * 0.7)
        superficie_particula = pygame.Surface((particula["tamano"], particula["tamano"]), pygame.SRCALPHA)
        superficie_particula.fill(color_centelleante)
        superficie_rotada = pygame.transform.rotate(superficie_particula, particula["angulo"])
        rect_particula = superficie_rotada.get_rect(center=(particula["x"], particula["y"]))
        pantalla.blit(superficie_rotada, rect_particula)


def dibujar_uaibot_saltando(pantalla, tiempo, imagen_uaibot, centro_x, borde_superior_y, opacidad):
    """Dibuja a UAIBOT rebotando sobre el borde superior del cartel, con
    'squash & stretch': se achata y ensancha cerca del piso (al aterrizar) y
    recupera su forma normal en el aire. Reescala la imagen YA CARGADA
    (nunca vuelve a leer el archivo del disco)."""
    velocidad_salto = 0.006  # qué tan rápido rebota (según tiempo real, no frames)
    altura_normalizada = abs(math.sin(tiempo * velocidad_salto))  # siempre entre 0 y 1

    amplitud_salto = 24  # píxeles máximos que se eleva en el salto
    desplazamiento_y = -altura_normalizada * amplitud_salto  # negativo = hacia arriba

    # Squash (achatado) cerca del piso, stretch (normal) en el aire
    escala_x = 1.15 - altura_normalizada * 0.15
    escala_y = 0.85 + altura_normalizada * 0.15

    ancho_base, alto_base = imagen_uaibot.get_size()
    nuevo_ancho = max(1, int(ancho_base * escala_x))
    nuevo_alto = max(1, int(alto_base * escala_y))
    imagen_escalada = pygame.transform.smoothscale(imagen_uaibot, (nuevo_ancho, nuevo_alto))
    imagen_escalada.set_alpha(int(255 * opacidad))  # misma opacidad que el resto del cartel (fade-in)

    rect_uaibot = imagen_escalada.get_rect(midbottom=(centro_x, borde_superior_y + desplazamiento_y))
    pantalla.blit(imagen_escalada, rect_uaibot)

# Punto7. ---------- FIN FUNCIONES NUEVAS ----------


def dibujar_cartel_completado(pantalla, fuente_grande, fuente_mediana, fuente_chica, estado, imagen_uaibot):
    tiempo = pygame.time.get_ticks()

    # Punto7. Progreso de aparición (0.0 a 1.0) según el tiempo real transcurrido
    # desde que se ganó, usando una duración de fade-in de ~600ms.
    tiempo_transcurrido = tiempo - estado["tiempo_completado"]
    progreso = min(1.0, tiempo_transcurrido / DURACION_FADE_MS)

    # 1) Fondo negro semitransparente, cubre toda la pantalla, opacidad creciente
    overlay = pygame.Surface((PANTALLA_ANCHO, PANTALLA_ALTO), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, int(180 * progreso)))
    pantalla.blit(overlay, (0, 0))

    # 2) Confeti (va antes del cartel para no quedar opacado por el fondo oscuro)
    dibujar_particulas_confeti(pantalla, estado, tiempo)

    # 3) Cartel "NIVEL COMPLETADO"
    cartel_ancho = 520
    cartel_alto = 180
    cartel_x = PANTALLA_ANCHO // 2 - cartel_ancho // 2
    cartel_y = PANTALLA_ALTO // 2 - cartel_alto // 2

    # Rectángulo con borde, dibujado sobre una superficie propia para poder
    # aplicarle el fade-in con un solo set_alpha()
    superficie_cartel = pygame.Surface((cartel_ancho, cartel_alto), pygame.SRCALPHA)
    pygame.draw.rect(superficie_cartel, COLOR_HUD_BG, (0, 0, cartel_ancho, cartel_alto), border_radius=12)
    pygame.draw.rect(superficie_cartel, COLOR_OK, (0, 0, cartel_ancho, cartel_alto), 4, border_radius=12)
    superficie_cartel.set_alpha(int(255 * progreso))
    pantalla.blit(superficie_cartel, (cartel_x, cartel_y))

    # Título, con leve crecimiento de escala (efecto "pop" al aparecer)
    texto_titulo = fuente_grande.render("NIVEL COMPLETADO", True, COLOR_OK)
    escala_titulo = 0.85 + 0.15 * progreso
    texto_titulo_escalado = pygame.transform.rotozoom(texto_titulo, 0, escala_titulo)
    texto_titulo_escalado.set_alpha(int(255 * progreso))
    pantalla.blit(texto_titulo_escalado,
                  (PANTALLA_ANCHO // 2 - texto_titulo_escalado.get_width() // 2, cartel_y + 50))

    # Subtítulo
    texto_subtitulo = fuente_mediana.render("Llegaste al merendero", True, COLOR_TEXTO)
    texto_subtitulo.set_alpha(int(255 * progreso))
    pantalla.blit(texto_subtitulo,
                  (PANTALLA_ANCHO // 2 - texto_subtitulo.get_width() // 2, cartel_y + 110))

    # Punto6. Aviso de reinicio con la tecla R
    texto_reinicio = fuente_chica.render("Presiona R para reiniciar", True, COLOR_TEXTO_TENUE)
    texto_reinicio.set_alpha(int(255 * progreso))
    pantalla.blit(texto_reinicio,
                  (PANTALLA_ANCHO // 2 - texto_reinicio.get_width() // 2, cartel_y + 140))

    # UAIBOT saltando, montado sobre el borde superior del cartel
    dibujar_uaibot_saltando(pantalla, tiempo, imagen_uaibot,
                            PANTALLA_ANCHO // 2, cartel_y, progreso)


def crear_estado_de_juego():
    entrada = (0, 0)      # Coordenada fija donde inicia UAIBOT, no puede ser pared
    merendero = (7, 11)   # Coordenada fija del objetivo final, no puede ser pared
 
    NUMERO_DE_PAREDES = 10  # Cantidad de paredes a generar; cambiar este valor escala el desafío
 
    # Punto5 (nuevo). Set con las celdas que jamás deben convertirse en pared
    posiciones_prohibidas = {entrada, merendero}
 
    # Punto5 (nuevo). Set vacío: aquí acumulamos las paredes válidas.
    # Un set no admite duplicados por diseño y la consulta "in" es O(1).
    conjunto_de_paredes = set()
 
    # Punto5 (nuevo). Generamos paredes al azar hasta juntar la cantidad exacta pedida.
    # Usamos while (no for) porque una coordenada repetida o prohibida no cuenta
    # como intento válido; el for asumiría que cada vuelta suma una pared.
    while len(conjunto_de_paredes) < NUMERO_DE_PAREDES:
        fila_aleatoria = random.randint(0, FILAS - 1)
        columna_aleatoria = random.randint(0, COLUMNAS - 1)
        celda_candidata = (fila_aleatoria, columna_aleatoria)
 
        if celda_candidata not in posiciones_prohibidas:
            conjunto_de_paredes.add(celda_candidata)
 
    estado_de_juego = {
        "merendero": merendero,
        "sendero": [entrada],
        "cursor": entrada,
        "ultimo_movimiento": 0,
        "completado": False,
        "pasos": 0,  #Punto1. 1) agregamos un contador de pasos en el estado del juego para ser creado.
        "paredes": list(conjunto_de_paredes),  # Convertimos el set a lista para mantener compatibilidad con el resto del juego
        "particulas_confeti": [],   # Punto7. vacía hasta que se gane
        "tiempo_completado": None,  # Punto7. se completa con get_ticks() al ganar
        "sin_movimientos": False,        # Punto extra 3. True cuando UAIBOT queda encerrado (derrota)
        "tiempo_sin_movimientos": None,  # Punto extra 3. instante "cero" para el fade-in del cartel de derrota
    }
    
    return estado_de_juego

#---------------------punto extra 3---------------------------------
def hay_movimientos_disponibles(estado):
    """Punto8. Revisa las 4 direcciones posibles desde el cursor actual y
    devuelve True si al menos una es una jugada válida (dentro de la grilla,
    no es pared y no fue visitada antes). Si ninguna dirección sirve,
    UAIBOT quedó completamente encerrado por paredes y/o su propio sendero."""
    fila_actual, columna_actual = estado["cursor"]
    direcciones = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # arriba, abajo, izquierda, derecha
    celdas_visitadas = set(estado["sendero"])  # set para que la consulta "in" sea O(1)

    for delta_fila, delta_columna in direcciones:
        fila_candidata = fila_actual + delta_fila
        columna_candidata = columna_actual + delta_columna

        if not en_grilla(fila_candidata, columna_candidata):
            continue  # se saldría del tablero, no cuenta como movimiento válido
        if (fila_candidata, columna_candidata) in estado["paredes"]:
            continue  # hay una pared en esa dirección
        if (fila_candidata, columna_candidata) in celdas_visitadas:
            continue  # ya pasó por ahí, no puede repetir sendero

        return True  # con encontrar UNA dirección válida alcanza para seguir jugando

    return False  # ninguna de las 4 direcciones sirvió: está encerrado

def verificar_bloqueo(estado, sonido_perder=None):
   #punto extra 3 . Mientras el juego no esté ganado ni ya marcado como perdido,revisa si a UAIBOT le quedan movimientos posibles. El guard evita que'tiempo_sin_movimientos' se reinicie en cada frame una vez detectado el bloqueo (si no, el fade-in nunca terminaría de completarse)."""
    if estado["completado"] or estado["sin_movimientos"]:
        return  # ya se definió el resultado del juego, no hay nada que revisar

    if not hay_movimientos_disponibles(estado):
        estado["sin_movimientos"] = True
        estado["tiempo_sin_movimientos"] = pygame.time.get_ticks()  # instante "cero" del fade-in

        # punto extra 4: Reproduce el sonido de derrota UNA sola vez, justo al detectar el bloqueo
        if sonido_perder is not None:
            sonido_perder.play()


def cargar_imagen_uaibot_triste():
# Carga UAIBOT_triste.png para el cartel de derrota. Si el archivo todavía no existe, en vez de romper el juego, genera una versión oscurecida de la imagen normal (misma filosofía defensiva que cargar_sonido_movimiento con su try/except).
    ruta_imagen = os.path.join(os.path.dirname(__file__), "UAIBOT_triste.png")
    try:
        imagen = pygame.image.load(ruta_imagen).convert_alpha()
        return pygame.transform.smoothscale(imagen, (TAMANO_CELDA * 2, TAMANO_CELDA * 2))
    except (FileNotFoundError, pygame.error) as error:
        print(f"Advertencia: no se encontró UAIBOT_triste.png ({error}). Se usará una versión oscurecida de UAIBOT.")
        imagen_normal = cargar_imagen_uaibot()
        imagen_oscura = imagen_normal.copy()
        # Multiplica cada píxel por un gris oscuro, conservando la transparencia original
        imagen_oscura.fill((90, 90, 90, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return pygame.transform.smoothscale(imagen_oscura, (TAMANO_CELDA * 2, TAMANO_CELDA * 2))

def dibujar_uaibot_triste(pantalla, tiempo, imagen_uaibot_triste, centro_x, borde_superior_y, opacidad):
    #punto extra 3 . Dibuja a UAIBOT con un balanceo lento y de poca amplitud(cabizbajo), muy distinto al salto festivo de la victoria: velocidad 4 veces más lenta y desplazamiento mucho menor, para transmitirdesánimo en vez de festejo.
    velocidad_balanceo = 0.0015  # mucho más lento que el salto de victoria (0.006)
    balanceo = math.sin(tiempo * velocidad_balanceo)  # oscila suavemente entre -1 y 1
    amplitud_balanceo = 6  # apenas unos pocos píxeles: un suspiro, no un salto
    desplazamiento_y = balanceo * amplitud_balanceo

    imagen_escalada = imagen_uaibot_triste.copy()
    imagen_escalada.set_alpha(int(255 * opacidad))  # mismo fade-in que el resto del cartel

    rect_uaibot_triste = imagen_escalada.get_rect(midbottom=(centro_x, borde_superior_y + desplazamiento_y))
    pantalla.blit(imagen_escalada, rect_uaibot_triste)

def dibujar_cartel_juego_terminado(pantalla, fuente_grande, fuente_mediana, fuente_chica, estado, imagen_uaibot_triste):
    #punto extra 3  Cartel de derrota cuando UAIBOT se quedó sin movimientos.Reutiliza el mismo mecanismo de fade-in que el cartel de victoria para mantener consistencia visual, con paleta roja y sin confeti
    tiempo = pygame.time.get_ticks()

    # Mismo cálculo de progreso (0.0 a 1.0) que usa el cartel de victoria
    tiempo_transcurrido = tiempo - estado["tiempo_sin_movimientos"]
    progreso = min(1.0, tiempo_transcurrido / DURACION_FADE_MS)

    # Fondo negro semitransparente, opacidad creciente
    overlay = pygame.Surface((PANTALLA_ANCHO, PANTALLA_ALTO), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, int(180 * progreso)))
    pantalla.blit(overlay, (0, 0))

    cartel_ancho = 520
    cartel_alto = 180
    cartel_x = PANTALLA_ANCHO // 2 - cartel_ancho // 2
    cartel_y = PANTALLA_ALTO // 2 - cartel_alto // 2

    # Caja del cartel, con borde rojo en vez de verde
    superficie_cartel = pygame.Surface((cartel_ancho, cartel_alto), pygame.SRCALPHA)
    pygame.draw.rect(superficie_cartel, COLOR_HUD_BG, (0, 0, cartel_ancho, cartel_alto), border_radius=12)
    pygame.draw.rect(superficie_cartel, COLOR_PELIGRO, (0, 0, cartel_ancho, cartel_alto), 4, border_radius=12)
    superficie_cartel.set_alpha(int(255 * progreso))
    pantalla.blit(superficie_cartel, (cartel_x, cartel_y))

    # Título
    texto_titulo = fuente_grande.render("JUEGO TERMINADO", True, COLOR_PELIGRO)
    texto_titulo.set_alpha(int(255 * progreso))
    pantalla.blit(texto_titulo,
                  (PANTALLA_ANCHO // 2 - texto_titulo.get_width() // 2, cartel_y + 50))

    # Subtítulo
    texto_subtitulo = fuente_mediana.render("Te quedaste sin movimientos", True, COLOR_TEXTO)
    texto_subtitulo.set_alpha(int(255 * progreso))
    pantalla.blit(texto_subtitulo,
                  (PANTALLA_ANCHO // 2 - texto_subtitulo.get_width() // 2, cartel_y + 110))

    # Aviso de reinicio con la tecla R
    texto_reinicio = fuente_chica.render("Presiona R para reiniciar", True, COLOR_TEXTO_TENUE)
    texto_reinicio.set_alpha(int(255 * progreso))
    pantalla.blit(texto_reinicio,
                  (PANTALLA_ANCHO // 2 - texto_reinicio.get_width() // 2, cartel_y + 140))

    # UAIBOT triste, montado sobre el borde superior del cartel
    dibujar_uaibot_triste(pantalla, tiempo, imagen_uaibot_triste,
                          PANTALLA_ANCHO // 2, cartel_y, progreso)
    
#-------------------fin punto extra 3 --------------------------------------

def cargar_imagen_uaibot():
    ruta_imagen = os.path.join(os.path.dirname(__file__), "UAIBOT.png")
    imagen = pygame.image.load(ruta_imagen).convert_alpha()
    return pygame.transform.smoothscale(imagen, (TAMANO_CELDA - 4, TAMANO_CELDA - 4))

# Punto2. 1)le decimos al programa que estamos asignando una nueva imagen, en este caso del merendero.

def cargar_imagen_merendero():
    ruta_imagen_merendero = os.path.join(os.path.dirname(__file__), "merendero.png")
    imagen = pygame.image.load(ruta_imagen_merendero).convert_alpha()
    return pygame.transform.smoothscale(imagen, (TAMANO_CELDA - 8, TAMANO_CELDA - 8))

#----------------------------------------------------------------------------------------

# Punto3. Cargamos el sonido de movimiento UNA sola vez, antes del bucle principal,
# igual que ya hacemos con las imágenes de UAIBOT y el merendero.

def cargar_sonido_movimiento():
    # Ruta al archivo mp3 dentro de la carpeta "sonidos"
    ruta_sonido = os.path.join(os.path.dirname(__file__), "sonidos", "pasos_movimientos.mp3")
    try:
        sonido = pygame.mixer.Sound(ruta_sonido)  # Carga el sonido en memoria
        sonido.set_volume(0.5)  # Volumen del efecto (rango de 0.0 a 1.0)
        return sonido
    except (FileNotFoundError, pygame.error) as error:
        # Si el archivo no existe o Pygame no puede decodificar el mp3,
        # el juego sigue funcionando sin sonido en vez de romperse
        print(f"Advertencia: no se pudo cargar el sonido de movimiento ({error})")
        return None

#------------------------------------------------------------------------------------------

#-----------------------------punto extra 4 sonido_perder-----------------------------------
def cargar_sonido_perder():
    # Ruta al archivo mp3 dentro de la carpeta "sonidos"
    ruta_sonido = os.path.join(os.path.dirname(__file__), "sonidos", "sonido_perder.mp3")
    try:
        sonido = pygame.mixer.Sound(ruta_sonido)  # Carga el sonido en memoria
        sonido.set_volume(0.5)  # Volumen del efecto (rango de 0.0 a 1.0)
        return sonido
    except (FileNotFoundError, pygame.error) as error:
        # Si el archivo no existe o Pygame no puede decodificar el mp3,
        # el juego sigue funcionando sin sonido en vez de romperse
        print(f"Advertencia: no se pudo cargar el sonido de derrota ({error})")
        return None
    
    #-----------------------------fin punto extra 4 sonido_perder--------------------------------------------------------------

    #-----------------------------punto extra 5 sonido_ganar-----------------------------------
def cargar_sonido_ganar():
    # Ruta al archivo mp3 dentro de la carpeta "sonidos"
    ruta_sonido = os.path.join(os.path.dirname(__file__), "sonidos", "sonido_ganar.mp3")
    try:
        sonido = pygame.mixer.Sound(ruta_sonido)  # Carga el sonido en memoria
        sonido.set_volume(0.5)  # Volumen del efecto (rango de 0.0 a 1.0)
        return sonido
    except (FileNotFoundError, pygame.error) as error:
        # Si el archivo no existe o Pygame no puede decodificar el mp3,
        # el juego sigue funcionando sin sonido en vez de romperse
        print(f"Advertencia: no se pudo cargar el sonido de victoria ({error})")
        return None
#-----------------------------fin sonido_ganar--------------------------------------------
def main():
    pygame.init()
    pygame.display.set_caption("OFIRCA 2026 - Ronda 1: Inicio")
    pantalla = pygame.display.set_mode((PANTALLA_ANCHO, PANTALLA_ALTO))
    reloj = pygame.time.Clock()

    fuente_grande = pygame.font.SysFont("consolas", 28, bold=True)
    fuente_mediana = pygame.font.SysFont("consolas", 17)
    fuente_chica = pygame.font.SysFont("consolas", 14)

    imagen_uaibot = cargar_imagen_uaibot()
    imagen_merendero = cargar_imagen_merendero() #punto2. 3)le decimos al programa que al ejecutar el juego, tambien se ejecute la imagen de merendero en el lugar asignado.
    imagen_uaibot_triste = cargar_imagen_uaibot_triste()  # Punto8. se carga una sola vez, como las demás

    
    sonido_movimiento = cargar_sonido_movimiento()  #Punto3. Se carga una sola vez
    sonido_perder = cargar_sonido_perder()  #punto extra 4 Se carga una sola vez, igual que sonido_movimiento
    sonido_ganar = cargar_sonido_ganar()   #punto extra 5

    estado = crear_estado_de_juego()

    juego_en_ejecucion = True

    while juego_en_ejecucion:
        ahora = pygame.time.get_ticks()
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                juego_en_ejecucion = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    juego_en_ejecucion = False
                 # Punto6. Detectamos la tecla R como un evento KEYDOWN (una sola vez por
                # pulsación), igual que ESC, en lugar de sondear con key.get_pressed().
                # Al estar fuera del "if not estado['completado']" de más abajo, esta
                # comprobación se ejecuta siempre, sin importar si el nivel ya se ganó.
                # Punto7. Como crear_estado_de_juego() también resetea
                # "particulas_confeti" y "tiempo_completado", reiniciar con R 
                # borra automáticamente la animación de victoria sin lógica extra.
                elif evento.key == pygame.K_r:
                    # Reiniciamos el nivel llamando de nuevo a la fábrica de estado:
                    # así el sendero, el cursor, los pasos y el flag "completado"
                    # vuelven todos a su valor inicial en un solo lugar (sin duplicar lógica)

                    estado = crear_estado_de_juego ()

        if estado["completado"]:
            # Punto7. Mientras el nivel esté completado, actualizamos el confeti
            actualizar_particulas_confeti(estado)
        elif estado["sin_movimientos"]:
            pass  # Punto extra 3. En derrota no hay animación que actualizar cuadro a cuadro
        else:
            if ahora - estado["ultimo_movimiento"] >= COOLDOWN_MS:
                teclas = pygame.key.get_pressed()
                delta_fila, delta_columna = 0, 0
                if teclas[pygame.K_UP]:
                    delta_fila = -1
                elif teclas[pygame.K_DOWN]:
                    delta_fila = 1
                elif teclas[pygame.K_LEFT]:
                    delta_columna = -1
                elif teclas[pygame.K_RIGHT]:
                    delta_columna = 1
                if delta_fila != 0 or delta_columna != 0:
                    mover_uaibot(estado, delta_fila, delta_columna, sonido_movimiento, sonido_ganar)
                    estado["ultimo_movimiento"] = ahora

            # Punto extra 3. Revisamos cada frame (solo 4 comprobaciones) si
            # UAIBOT quedó encerrado, incluso si todavía no se movió en absoluto.
            verificar_bloqueo(estado, sonido_perder)


        pantalla.fill(COLOR_FONDO)
        dibujar_grilla(pantalla, estado, fuente_chica, imagen_uaibot, imagen_merendero) #punto2. 4)le decimos que la imagen del merendero debe aparecer en la pantalla al ejecutarde asi como las demas funciones. 
        dibujar_hud(pantalla, fuente_mediana, fuente_chica, estado)
        if estado["completado"]:
             dibujar_cartel_completado(pantalla, fuente_grande, fuente_mediana, fuente_chica, estado, imagen_uaibot)
        elif estado["sin_movimientos"]:
             # Punto extra 3. Cartel de derrota cuando UAIBOT se quedó sin movimientos posibles
             dibujar_cartel_juego_terminado(pantalla, fuente_grande, fuente_mediana, fuente_chica, estado, imagen_uaibot_triste)
        pygame.display.flip()
        reloj.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()