# Configurador del GameSir Cyclone 2 para Linux

[![Repositorio](https://img.shields.io/badge/GitHub-CCVC7%2Fcyclone2--linux--configurator-181717?logo=github)](https://github.com/CCVC7/cyclone2-linux-configurator)
![Licencia MIT](https://img.shields.io/badge/licencia-MIT-E5484D)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![Qt / PySide6](https://img.shields.io/badge/Qt-PySide6-41CD52?logo=qt&logoColor=white)
![Plataforma Linux](https://img.shields.io/badge/plataforma-Linux-FCC624?logo=linux&logoColor=black)

**Repositorio:** https://github.com/CCVC7/cyclone2-linux-configurator

App de escritorio, gratuita y de código abierto, para configurar el mando **GameSir Cyclone 2** en Linux. Sirve para cambiar botones, crear macros para los botones traseros, ajustar sticks y gatillos, elegir las luces y administrar perfiles, sin Windows ni máquinas virtuales.

![Ventana principal del configurador](docs/captura.png)

> ⚠️ **Proyecto no oficial**, sin relación con GameSir. El protocolo de comunicación viene de ingeniería inversa comunitaria. La app guarda un respaldo antes de escribir y nunca toca el firmware. Aun así, úsala bajo tu propio riesgo.

---

## Índice

- [¿Por qué existe?](#por-qué-existe)
- [Funciones](#funciones)
- [Cómo se usa](#cómo-se-usa)
- [Instalación](#instalación)
- [Compatibilidad](#compatibilidad)
- [Seguridad: cómo protege tu mando](#seguridad-cómo-protege-tu-mando)
- [Línea de comandos](#línea-de-comandos)
- [Solución de problemas](#solución-de-problemas)
- [Limitaciones conocidas](#limitaciones-conocidas)
- [Cómo funciona por dentro](#cómo-funciona-por-dentro)
- [Créditos](#créditos)
- [Licencia](#licencia)

---

## ¿Por qué existe?

El Cyclone 2 guarda su configuración dentro del propio mando: reasignaciones, macros de los botones traseros L4/R4, zonas muertas, luces y cuatro perfiles. Para cambiarla, GameSir solo ofrece un programa para Windows y una app para el móvil.

En Linux el mando funciona como un gamepad Xbox normal, pero no había manera de cambiar esa configuración. Por ejemplo, para quitar una macro que se dispara sin querer al tocar un botón trasero.

Este proyecto resuelve eso con una interfaz gráfica de estilo parecido al programa original. La app habla directamente con el mando por su canal HID de configuración.

## Funciones

### 🎮 Mando interactivo
- El mando está dibujado en el centro de la ventana.
- Al pasar el ratón sobre un botón te dice qué hace, y con un **clic** cambias su función.
- **Vista en vivo:** cuando pulsas el mando real, el botón se ilumina en pantalla, los sticks se mueven y los gatillos llenan su barra.
- Los botones que modificaste llevan un aro rojo.
- Las luces del dibujo muestran tus colores reales y **animan el efecto** que tiene el mando.
- Al pasar el ratón por una tarjeta, la parte del mando que configura parpadea, para que sepas siempre qué estás tocando.

### ⊕ Botones
- Cualquier botón (A, B, X, Y, LB, RB, LT, RT, L3, R3, cruceta, View, Menu, Home, Captura) puede convertirse en:
  - otro botón del mando, o una dirección de los sticks;
  - una **tecla del teclado** (letras, números, F1–F12, flechas, teclado numérico, multimedia…);
  - un **botón o la rueda del ratón**;
  - nada (desactivado).
- **Turbo**, con velocidad configurable de 1 a 30 pulsaciones por segundo.
- **Modo alternar:** una pulsación equivale a mantenerlo apretado.

### ⟲ Botones traseros L4 / R4 y macros
- Cada botón trasero puede reasignarse o dejarse sin acción.
- Cada uno puede tener una **macro de hasta 30 pasos**, y cada paso define qué tecla se pulsa, cuánto tiempo y cuánto se espera antes del siguiente.
- Una **línea de tiempo** muestra la secuencia y su duración total.
- **Grabar desde el mando:** pulsas «Grabar», haces la secuencia en el mando real y la app la convierte en pasos con sus tiempos.
- Opciones de la macro: activa o apagada, «solo mientras se mantiene» y «repetir en bucle».

### ◎ Sticks
- **Zona muerta** interior y **límite exterior**, ajustados con deslizadores.
- Un visor circular muestra la zona muerta y la posición del stick en tiempo real.
- Forma de la salida: **círculo** (normal) o **cuadrado** (sin corrección).

### ◢ Gatillos
- Zona muerta al inicio y final del recorrido de LT y RT.
- **Gatillo rápido** (hair trigger): el gatillo se activa con muy poco recorrido.
- Una barra muestra cuánto estás apretando cada gatillo en este momento.

### ✦ Luces
- Efecto activo (I a IV), brillo y velocidad.
- **Ajustes rápidos:** Fijo, Arcoíris, Pulso, Alterno, Blanco y Apagado.
- Color propio para cada zona: grip izquierdo, grip derecho, botón Home e indicador.

### ≋ Vibración y opciones
- Intensidad de cada motor de vibración, de 0 a 100 %.
- Frecuencia de sondeo: 250, 500 o 1000 Hz.
- Bloqueo de diagonales de la cruceta.
- Intercambio de A/B y X/Y, por separado para los modos XInput y Switch.

### Perfiles y respaldos
- Edita los **4 perfiles** y elige con un botón cuál queda activo en el mando.
- **Guarda y carga respaldos** completos en JSON: los 4 perfiles, la capa Shift y las luces.
- **Reconexión automática:** si el mando se duerme, la app te avisa («pulsa Home») y vuelve a conectarse sola.

![Editor de macros con línea de tiempo](docs/macro.png)

## Cómo se usa

1. Abre **«Configurador Cyclone 2»** desde el menú de aplicaciones. La app lee la configuración del mando, lo que tarda unos segundos.
2. Arriba elige el **perfil** que quieres editar.
3. Cambia lo que quieras:
   - Haz clic en un botón del dibujo, o en una fila de la tarjeta **Botones**, para cambiar su función.
   - Haz clic en **L4** o **R4** para cambiar su función o editar su macro.
   - Mueve los deslizadores de sticks, gatillos y luces.
4. Abajo verás cuántos **cambios pendientes** hay. Todavía no se ha enviado nada al mando.
5. Pulsa **«Aplicar al mando»** para guardarlos, o **«Descartar»** para volver atrás.
6. Si quieres que el perfil que editaste sea el que usa el mando, pulsa **«▶ Usar en el mando»**.

> Los cambios se guardan **en el mando**, así que se mantienen aunque lo conectes a otra PC, a una consola o al móvil.

## Instalación

### Requisitos
- **Python 3.9** o superior.
- **PySide6** (Qt para Python):
  - Fedora / Nobara: `sudo dnf install python3-pyside6`
  - Arch: `sudo pacman -S pyside6`
  - Otras: `pip install --user PySide6`
- **python3-evdev**, opcional: activa la vista en vivo y la grabación de macros.
  - Fedora / Nobara: `sudo dnf install python3-evdev`
  - Otras: `pip install --user evdev`

### Pasos

```bash
git clone https://github.com/CCVC7/cyclone2-linux-configurator.git
cd cyclone2-linux-configurator
./install.sh
```

El instalador hace tres cosas:
1. Copia la regla udev `70-gamesir-cyclone2.rules` a `/etc/udev/rules.d/`. Es lo único que pide `sudo`, y sirve para que tu usuario pueda hablar con el mando sin ser root.
2. Crea el lanzador `~/.local/bin/cyclone2-config`.
3. Añade **«Configurador Cyclone 2»** al menú de aplicaciones.

Después **desconecta y vuelve a conectar** el receptor o el cable, y abre la app.

Para desinstalar: `./install.sh --remove`. Tus respaldos se conservan en `~/.local/share/cyclone2-config/`.

## Compatibilidad

| Conexión | ID USB | Estado |
|---|---|---|
| Receptor 2.4 GHz, modo XInput | `3537:100b` | ✅ Probado (lectura, escritura, perfiles y luces) |
| Cable USB, modo XInput | `3537:1053` | ⚙️ Mismo protocolo según la comunidad; no probado aquí |
| Receptor con el mando dormido | `3537:0575` | 💤 Detectado: la app pide pulsar Home |
| Bluetooth / modo Switch / Android | — | ❌ No admiten configuración: cambia el mando a XInput |

Probado en Nobara (Fedora 44), KDE Plasma en Wayland, con kernel 7.3. Debería funcionar en cualquier distro con Python y Qt 6.

## Seguridad: cómo protege tu mando

- **Nada se escribe hasta pulsar «Aplicar al mando».** Mientras tanto, los cambios solo existen en la app.
- **Escribe solo lo que cambió:** compara byte a byte y envía únicamente los tramos modificados.
- **Verifica cada escritura** volviéndola a leer del mando. Si no coincide, lo reintenta y, si sigue fallando, te avisa.
- **Respaldo automático** antes de la primera escritura de cada sesión, en `~/.local/share/cyclone2-config/respaldos/`.
- **Nunca envía comandos peligrosos:** los de actualización de firmware, modo DFU y calibración están bloqueados en el código.
- La capa **Shift** (banco 5) es de solo lectura, porque su formato no está confirmado.

## Línea de comandos

Además de la app gráfica, incluye `c2.py` para usarlo desde la terminal:

```bash
./c2.py info                       # interfaz detectada y perfil activo
./c2.py backup respaldo.json       # copia completa de la configuración
./c2.py show [--profile N]         # botones traseros y sus macros, paso a paso
./c2.py disable L4                 # simula dejar L4 sin acción (muestra los bytes)
./c2.py disable L4 --apply         # lo aplica y verifica
./c2.py restore respaldo.json      # simula volver al respaldo
./c2.py restore respaldo.json --apply
```

Todo comando que cambia algo muestra primero el plan y solo escribe con `--apply`.

## Solución de problemas

**«Sin permiso para /dev/hidrawN»**
La regla udev no está instalada o el mando no se reconectó después de instalarla. Ejecuta `./install.sh` y desconecta y vuelve a conectar el receptor.

**«Mando dormido · pulsa el botón Home»**
Tras unos 10 minutos sin uso el mando se apaga y el receptor cambia de modo (`3537:0575`). Pulsa Home y la app se reconecta sola.

**«No encuentro el Cyclone 2»**
Comprueba que el mando esté en **modo XInput**: `lsusb` debe mostrar `3537:100b` con el receptor o `3537:1053` con cable. En modo Switch, Android o Bluetooth no acepta configuración.

**La vista en vivo no se mueve**
Instala `python3-evdev`. Los botones traseros L4/R4 no se iluminan en vivo porque el driver `xpad` no informa de ellos; aun así se configuran normalmente.

**Un cambio no se nota en el juego**
Asegúrate de haber pulsado «Aplicar al mando» y de que el perfil que editaste sea el activo: tiene un «•» en su pestaña. Steam Input también puede reasignar botones por su cuenta, así que revisa su configuración del juego.

## Limitaciones conocidas

- No configura todavía el **giroscopio** (Motion), porque su formato no está bien documentado.
- No cambia el **nombre** de los perfiles.
- No actualiza el **firmware**; eso se hace con el programa oficial en Windows.
- Las curvas de respuesta personalizadas de sticks y gatillos se leen y se conservan, pero aún no se editan.

## Cómo funciona por dentro

El mando expone, en su interfaz USB 1, una colección HID de fabricante (página `0xFFF0`). La app usa `/dev/hidrawN` así:

| Dirección | Formato | Uso |
|---|---|---|
| PC → mando | `0F op …` (64 bytes) | comando |
| Mando → PC | `10 op …` | respuesta |
| Mando → PC | `12 …` | estado en vivo (se ignora) |

| Comando | Qué hace |
|---|---|
| `0F 04 banco offH offL len` | leer hasta 58 bytes |
| `0F 03 banco offH offL len datos…` | escribir (efecto inmediato y permanente) |
| `0F 0B` | consultar el perfil activo |
| `0F 07 n` | activar el perfil `n` |

Los bancos 1 a 4 son los perfiles (680 bytes cada uno), el 5 es la capa Shift y el `0x20` las luces (635 bytes). El mapa completo de bytes está en [`c2lib.py`](c2lib.py).

**Estructura del código**

| Archivo | Qué es |
|---|---|
| [`c2lib.py`](c2lib.py) | protocolo HID, mapa de bytes y tabla de teclas |
| [`c2gui.py`](c2gui.py) | ventana principal, tarjetas, diálogos de botón y de macro |
| [`c2widgets.py`](c2widgets.py) | estilo visual, componentes y dibujo interactivo del mando |
| [`c2live.py`](c2live.py) | lectura en vivo de botones, sticks y gatillos (evdev) |
| [`c2.py`](c2.py) | línea de comandos |
| [`install.sh`](install.sh) | instalador y desinstalador |
| [`70-gamesir-cyclone2.rules`](70-gamesir-cyclone2.rules) | regla udev de acceso al mando |

## Créditos

El protocolo y el mapa de bytes vienen del trabajo de ingeniería inversa de:

- [Yakuru-43/cyclone2-linux](https://github.com/Yakuru-43/cyclone2-linux)
- [MiguelSanzBr/gamesir-cyclone2-linux](https://github.com/MiguelSanzBr/gamesir-cyclone2-linux)
- [pedrosegato/gamesir-reverse-engineering](https://github.com/pedrosegato/gamesir-reverse-engineering)

Este proyecto aporta la interfaz gráfica, la vista en vivo, la grabación de macros, la reconexión automática y el sistema de escritura verificada con respaldos.

## Licencia

[MIT](LICENSE). GameSir y Cyclone 2 son marcas de sus respectivos dueños. Este proyecto no está afiliado a GameSir ni cuenta con su respaldo.

---

¿Encontraste un fallo o tienes una idea? Abre un *issue* en https://github.com/CCVC7/cyclone2-linux-configurator/issues
