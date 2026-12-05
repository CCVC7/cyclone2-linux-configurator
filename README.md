# Configurador del GameSir Cyclone 2 para Linux

App de escritorio para configurar el mando **GameSir Cyclone 2** en Linux sin el programa oficial, que solo existe para Windows. Funciona por el receptor de 2.4 GHz o por cable, en modo XInput.

![Ventana principal](docs/captura.png)

> Proyecto **no oficial**, sin relación con GameSir. El protocolo viene de ingeniería inversa comunitaria. Haz un respaldo antes de cambiar nada y úsalo bajo tu propio riesgo.

## Qué hace

- **Mando interactivo:**
  - Al hacer clic en un botón del dibujo eliges qué hace.
  - Al pulsar el mando real, el botón se ilumina en pantalla, los sticks se mueven y los gatillos llenan su barra.
  - Las luces del dibujo animan el efecto activo.
- **Botones:** cualquier botón puede convertirse en otro botón, en una tecla del teclado o en un clic del ratón. También admite turbo y modo alternar.
- **Botones traseros L4/R4 y macros:** cada uno puede tener una macro de hasta 30 pasos. El editor muestra los pasos en una línea de tiempo y permite **grabar la macro pulsando el mando**.
- **Sticks y gatillos:** zona muerta, límite exterior, forma del stick (círculo o cuadrado) y gatillo rápido.
- **Luces:** efecto activo, ajustes rápidos (fijo, arcoíris, pulso, alterno, blanco, apagado), brillo, velocidad y color por zona.
- **Perfiles:** edita los perfiles 1 a 4 y elige cuál queda activo en el mando.
- **General:** vibración, frecuencia de sondeo (250, 500 o 1000 Hz), bloqueo de diagonales e intercambio A/B y X/Y.
- **Respaldos:** guarda y carga la configuración completa.
- **Reconexión automática:** si el mando se duerme, la app lo indica y se reconecta sola al pulsar Home.

![Editor de macros](docs/macro.png)

## Seguridad

- Nada se envía al mando hasta pulsar **«Aplicar al mando»**.
- Solo se escriben los bytes que cambiaron, y cada escritura se verifica volviéndola a leer.
- Antes de la primera escritura de cada sesión se guarda un respaldo automático en `~/.local/share/cyclone2-config/respaldos/`.
- Nunca se envían comandos de firmware, DFU ni calibración.

## Requisitos

- Python 3.9 o superior con **PySide6**.
  - Fedora/Nobara: `sudo dnf install python3-pyside6`
  - Otras distros: `pip install --user PySide6`
- Opcional: **python3-evdev**, para la vista en vivo y la grabación de macros.
- Mando en **modo XInput**. Los IDs USB son `3537:100b` con el receptor y `3537:1053` con cable.

## Instalación

```bash
git clone https://github.com/CCVC7/cyclone2-linux-configurator.git
cd cyclone2-linux-configurator
./install.sh
```

El instalador pide `sudo` solo para instalar la regla udev (`70-gamesir-cyclone2.rules`), que permite al usuario acceder al mando sin ser root. Después desconecta y vuelve a conectar el receptor, y abre **«Configurador Cyclone 2»** desde el menú.

Para desinstalar: `./install.sh --remove`.

## Línea de comandos

```bash
./c2.py info                     # perfil activo
./c2.py backup respaldo.json     # copia de toda la configuración
./c2.py show                     # L4/R4 y sus macros
./c2.py disable L4 [--apply]     # dejar un botón trasero sin acción
./c2.py restore respaldo.json [--apply]
```

Los comandos que cambian algo solo muestran el plan si no se añade `--apply`.

## Archivos

| Archivo | Qué es |
|---|---|
| `c2lib.py` | protocolo HID y mapa de bytes de la configuración |
| `c2gui.py` | app gráfica (ventana, tarjetas y diálogos) |
| `c2widgets.py` | estilo, componentes y dibujo interactivo del mando |
| `c2live.py` | lectura en vivo de botones y sticks (evdev) |
| `c2.py` | línea de comandos |
| `install.sh` | instalador para el usuario actual |

## Protocolo, en breve

Usa el canal HID vendor (página `0xFFF0`) de la interfaz 1. Los comandos salen como `0F op …` y las respuestas llegan como `10 …`:

- `04` lee un tramo.
- `03` escribe un tramo (el cambio es inmediato y permanente).
- `0B` consulta el perfil activo.
- `07` cambia de perfil.

Cada perfil ocupa 680 bytes y las luces están en un banco aparte.

## Créditos

El protocolo y el mapa de bytes vienen del trabajo de ingeniería inversa de:

- [Yakuru-43/cyclone2-linux](https://github.com/Yakuru-43/cyclone2-linux)
- [MiguelSanzBr/gamesir-cyclone2-linux](https://github.com/MiguelSanzBr/gamesir-cyclone2-linux)
- [pedrosegato/gamesir-reverse-engineering](https://github.com/pedrosegato/gamesir-reverse-engineering)

## Licencia

MIT. GameSir y Cyclone 2 son marcas de sus respectivos dueños.
