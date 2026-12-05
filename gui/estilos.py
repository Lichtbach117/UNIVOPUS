"""Apariencia de la ventana de escritorio: paletas clara y oscura y estilos de ttk.

Usa los mismos colores que la versión web (azul primario, barra lateral oscura, modo oscuro),
así las dos interfaces se ven como una sola aplicación. Toda la configuración de estilos vive aquí;
las pantallas solo eligen el nombre del estilo (por ejemplo «Tarjeta.TFrame»).
"""
import json
import tkinter
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk

ARCHIVO_DE_PREFERENCIAS = Path.home() / ".univopus_gui.json"

PALETAS = {
    "claro": {
        "fondo": "#f1f5f9", "superficie": "#ffffff", "superficie_alt": "#f8fafc", "borde": "#e2e8f0", "borde_fuerte": "#cbd5e1",
        "texto": "#0f172a", "apagado": "#64748b", "primario": "#2563eb", "primario_hover": "#1d4ed8",
        "sobre_primario": "#ffffff", "barra": "#1e293b", "barra_hover": "#334155", "barra_texto": "#e2e8f0",
        "barra_apagado": "#94a3b8", "ok": "#16a34a", "ok_bg": "#dcfce7", "ok_texto": "#166534",
        "error": "#dc2626", "error_bg": "#fee2e2", "error_texto": "#991b1b",
        "aviso": "#d97706", "aviso_bg": "#fef3c7", "aviso_texto": "#92400e",
        "info_bg": "#dbeafe", "info_texto": "#1e40af", "final": "#7c3aed",
    },
    "oscuro": {
        "fondo": "#0f172a", "superficie": "#1e293b", "superficie_alt": "#172033", "borde": "#334155", "borde_fuerte": "#475569",
        "texto": "#e2e8f0", "apagado": "#94a3b8", "primario": "#3b82f6", "primario_hover": "#2563eb",
        "sobre_primario": "#ffffff", "barra": "#0b1120", "barra_hover": "#1e293b", "barra_texto": "#e2e8f0",
        "barra_apagado": "#64748b", "ok": "#22c55e", "ok_bg": "#14532d", "ok_texto": "#bbf7d0",
        "error": "#ef4444", "error_bg": "#7f1d1d", "error_texto": "#fecaca",
        "aviso": "#f59e0b", "aviso_bg": "#78350f", "aviso_texto": "#fde68a",
        "info_bg": "#1e3a8a", "info_texto": "#bfdbfe", "final": "#8b5cf6",
    },
}

_modo_actual = "claro"


def leer_modo_guardado() -> str:
    """Lee el modo (claro u oscuro) que el usuario dejó la última vez; «claro» si no hay nada."""
    try:
        modo = json.loads(ARCHIVO_DE_PREFERENCIAS.read_text(encoding="utf-8")).get("modo")
    except (OSError, ValueError, AttributeError):
        return "claro"
    return modo if modo in PALETAS else "claro"


def guardar_modo(modo: str) -> None:
    """Guarda el modo elegido para la próxima vez (si no se puede escribir, no pasa nada)."""
    try:
        ARCHIVO_DE_PREFERENCIAS.write_text(json.dumps({"modo": modo}), encoding="utf-8")
    except OSError:
        pass


def modo() -> str:
    """Entrega el modo en uso: «claro» u «oscuro»."""
    return _modo_actual


def paleta() -> dict:
    """Entrega los colores del modo en uso."""
    return PALETAS[_modo_actual]


def etiqueta_de_fila(indice: int) -> str:
    """Etiqueta de Treeview para rayar las filas alternadas: «par» o «impar»."""
    return "par" if indice % 2 == 0 else "impar"


def aplicar_tema(raiz: tkinter.Misc, nuevo_modo: str | None = None) -> None:
    """Configura todos los estilos de ttk y recolorea los widgets clásicos de Tk.

    Args:
        raiz (tkinter.Misc): la ventana principal.
        nuevo_modo (str | None): «claro» u «oscuro»; si es None se mantiene el modo actual.
    """
    global _modo_actual
    if nuevo_modo in PALETAS:
        _modo_actual = nuevo_modo
    c = paleta()
    estilo = ttk.Style(raiz)
    estilo.theme_use("clam")

    tipografia = tkfont.nametofont("TkDefaultFont")
    tipografia.configure(size=10)
    tkfont.nametofont("TkTextFont").configure(size=10)
    familia = tipografia.actual("family")
    negrita = (familia, 10, "bold")
    raiz.configure(background=c["fondo"])

    estilo.configure(".", background=c["fondo"], foreground=c["texto"], bordercolor=c["borde"],
                     lightcolor=c["fondo"], darkcolor=c["fondo"], troughcolor=c["superficie_alt"],
                     focuscolor=c["primario"], insertcolor=c["texto"], font=(familia, 10))
    estilo.configure("TFrame", background=c["fondo"])
    estilo.configure("TLabel", background=c["fondo"], foreground=c["texto"])
    estilo.configure("TSeparator", background=c["borde"])

    # --- Textos
    estilo.configure("Titulo.TLabel", font=(familia, 18, "bold"))
    estilo.configure("Subtitulo.TLabel", font=(familia, 12, "bold"))
    estilo.configure("Apagado.TLabel", foreground=c["apagado"])
    estilo.configure("Tarjeta.Apagado.TLabel", background=c["superficie"], foreground=c["apagado"])
    estilo.configure("Tarjeta.TLabel", background=c["superficie"])
    estilo.configure("TarjetaTitulo.TLabel", background=c["superficie"], font=(familia, 11, "bold"))
    estilo.configure("Cifra.TLabel", background=c["superficie"], font=(familia, 26, "bold"))
    estilo.configure("CifraGrande.TLabel", background=c["superficie"], font=(familia, 30, "bold"))
    estilo.configure("Dato.TLabel", background=c["superficie"], font=(familia, 14, "bold"))
    for nombre, color in (("Aprobada", c["ok"]), ("Imposible", c["error"]), ("Necesita", c["primario"]),
                          ("En_curso", c["primario"]), ("Sin_notas", c["apagado"])):
        estilo.configure(f"Cifra{nombre}.TLabel", background=c["superficie"], foreground=color,
                         font=(familia, 24, "bold"))

    for nombre, color in (("Pendientes", c["aviso"]), ("Progreso", c["primario"]),
                          ("Vencidas", c["error"]), ("Completadas", c["ok"])):
        estilo.configure(f"Contador{nombre}.TLabel", background=c["superficie"], foreground=color,
                         font=(familia, 28, "bold"))

    # --- Tarjetas y marcos
    estilo.configure("Tarjeta.TFrame", background=c["superficie"], relief="solid", borderwidth=1,
                     bordercolor=c["borde"], lightcolor=c["borde"], darkcolor=c["borde"])
    estilo.configure("Plano.TFrame", background=c["superficie"])
    for nombre, color in (("Aprobada", c["ok"]), ("Imposible", c["error"]), ("Necesita", c["primario"]),
                          ("En_curso", c["primario"]), ("Sin_notas", c["borde"])):
        estilo.configure(f"Resultado{nombre}.TFrame", background=c["superficie"], relief="solid",
                         borderwidth=2, bordercolor=color, lightcolor=color, darkcolor=color)
    estilo.configure("TLabelframe", background=c["fondo"], bordercolor=c["borde"], lightcolor=c["borde"],
                     darkcolor=c["borde"], relief="solid", borderwidth=1)
    estilo.configure("TLabelframe.Label", background=c["fondo"], foreground=c["apagado"], font=negrita)

    # --- Botones
    estilo.configure("TButton", background=c["superficie_alt"], foreground=c["texto"], bordercolor=c["borde_fuerte"],
                     lightcolor=c["superficie_alt"], darkcolor=c["superficie_alt"], padding=(12, 6), relief="flat",
                     borderwidth=1)
    estilo.map("TButton", background=[("pressed", c["borde"]), ("active", c["borde"])],
               bordercolor=[("active", c["primario"])])
    estilo.configure("Primario.TButton", background=c["primario"], foreground=c["sobre_primario"],
                     bordercolor=c["primario"], lightcolor=c["primario"], darkcolor=c["primario"])
    estilo.map("Primario.TButton", background=[("pressed", c["primario_hover"]), ("active", c["primario_hover"])],
               foreground=[("disabled", c["borde"])])
    estilo.configure("Peligro.TButton", foreground=c["error"])
    estilo.map("Peligro.TButton", background=[("active", c["error_bg"])], bordercolor=[("active", c["error"])])
    estilo.configure("Flecha.TButton", padding=(10, 4), font=(familia, 12, "bold"))

    # --- Barra lateral
    estilo.configure("Barra.TFrame", background=c["barra"])
    estilo.configure("Barra.TLabel", background=c["barra"], foreground=c["barra_texto"])
    estilo.configure("BarraTitulo.TLabel", background=c["barra"], foreground="#ffffff", font=(familia, 16, "bold"))
    estilo.configure("BarraApagado.TLabel", background=c["barra"], foreground=c["barra_apagado"],
                     font=(familia, 8, "bold"))
    estilo.configure("Barra.TSeparator", background=c["barra_hover"])
    estilo.configure("Barra.TButton", background=c["barra"], foreground=c["barra_texto"], anchor="w",
                     padding=(14, 8), relief="flat", borderwidth=0, bordercolor=c["barra"],
                     lightcolor=c["barra"], darkcolor=c["barra"])
    estilo.map("Barra.TButton", background=[("active", c["barra_hover"]), ("pressed", c["barra_hover"])],
               bordercolor=[("active", c["barra_hover"])])
    estilo.configure("BarraActivo.TButton", background=c["primario"], foreground="#ffffff", anchor="w",
                     padding=(14, 8), relief="flat", borderwidth=0, bordercolor=c["primario"],
                     lightcolor=c["primario"], darkcolor=c["primario"], font=negrita)
    estilo.map("BarraActivo.TButton", background=[("active", c["primario"])], bordercolor=[("active", c["primario"])])

    # --- Barra de estado
    estilo.configure("Estado.TFrame", background=c["superficie"], relief="flat")
    estilo.configure("Estado.TLabel", background=c["superficie"], foreground=c["texto"])

    # --- Campos de texto
    estilo.configure("TEntry", fieldbackground=c["superficie"], foreground=c["texto"], bordercolor=c["borde_fuerte"],
                     lightcolor=c["borde_fuerte"], darkcolor=c["borde_fuerte"], padding=5, insertcolor=c["texto"])
    estilo.map("TEntry", bordercolor=[("focus", c["primario"])], lightcolor=[("focus", c["primario"])],
               darkcolor=[("focus", c["primario"])])
    estilo.configure("TCombobox", fieldbackground=c["superficie"], background=c["superficie"],
                     foreground=c["texto"], bordercolor=c["borde_fuerte"], arrowcolor=c["apagado"], padding=4,
                     selectbackground=c["superficie"], selectforeground=c["texto"])
    estilo.map("TCombobox", fieldbackground=[("readonly", c["superficie"])], bordercolor=[("focus", c["primario"])])
    raiz.option_add("*TCombobox*Listbox.background", c["superficie"])
    raiz.option_add("*TCombobox*Listbox.foreground", c["texto"])
    raiz.option_add("*TCombobox*Listbox.selectBackground", c["primario"])
    raiz.option_add("*TCombobox*Listbox.selectForeground", c["sobre_primario"])
    estilo.configure("TCheckbutton", background=c["fondo"], foreground=c["texto"])
    estilo.configure("TScrollbar", background=c["borde"], troughcolor=c["superficie_alt"], bordercolor=c["superficie_alt"],
                     arrowcolor=c["apagado"], relief="flat")
    estilo.map("TScrollbar", background=[("active", c["apagado"])])

    # --- Tablas
    estilo.configure("Treeview", background=c["superficie"], fieldbackground=c["superficie"],
                     foreground=c["texto"], rowheight=28, bordercolor=c["borde"], lightcolor=c["borde"],
                     darkcolor=c["borde"], relief="flat", borderwidth=1)
    estilo.map("Treeview", background=[("selected", c["primario"])], foreground=[("selected", c["sobre_primario"])])
    estilo.configure("Treeview.Heading", background=c["superficie_alt"], foreground=c["texto"], relief="flat",
                     font=negrita, padding=(8, 6), bordercolor=c["borde"], lightcolor=c["superficie_alt"],
                     darkcolor=c["superficie_alt"])
    estilo.map("Treeview.Heading", background=[("active", c["borde"])])

    # --- Pestañas
    estilo.configure("TNotebook", background=c["fondo"], bordercolor=c["borde"], tabmargins=(0, 4, 0, 0))
    estilo.configure("TNotebook.Tab", background=c["superficie_alt"], foreground=c["apagado"], padding=(16, 7),
                     bordercolor=c["borde"], lightcolor=c["superficie_alt"], darkcolor=c["superficie_alt"])
    estilo.map("TNotebook.Tab", background=[("selected", c["superficie"])], foreground=[("selected", c["primario"])],
               lightcolor=[("selected", c["superficie"])])

    # --- Barra de progreso
    estilo.configure("Horizontal.TProgressbar", background=c["primario"], troughcolor=c["superficie_alt"],
                     bordercolor=c["borde"], lightcolor=c["primario"], darkcolor=c["primario"], thickness=10)

    # --- Calendario y etiquetas de color (chips)
    estilo.configure("Dia.TFrame", background=c["superficie"], relief="solid", borderwidth=1,
                     bordercolor=c["borde"], lightcolor=c["borde"], darkcolor=c["borde"])
    estilo.configure("DiaFuera.TFrame", background=c["superficie_alt"], relief="solid", borderwidth=1,
                     bordercolor=c["borde"], lightcolor=c["borde"], darkcolor=c["borde"])
    estilo.configure("DiaHoy.TFrame", background=c["superficie"], relief="solid", borderwidth=2,
                     bordercolor=c["primario"], lightcolor=c["primario"], darkcolor=c["primario"])
    estilo.configure("Dia.TLabel", background=c["superficie"], foreground=c["texto"], font=negrita)
    estilo.configure("DiaFuera.TLabel", background=c["superficie_alt"], foreground=c["apagado"])
    estilo.configure("DiaHoy.TLabel", background=c["superficie"], foreground=c["primario"], font=negrita)
    estilo.configure("DiaCabecera.TFrame", background=c["superficie"])
    estilo.configure("DiaCabeceraFuera.TFrame", background=c["superficie_alt"])
    estilo.configure("DiaBoton.TLabel", background=c["superficie"], foreground=c["apagado"], font=(familia, 12, "bold"),
                     padding=(6, 0), anchor="center")
    estilo.configure("DiaBotonFuera.TLabel", background=c["superficie_alt"], foreground=c["apagado"],
                     font=(familia, 12, "bold"), padding=(6, 0), anchor="center")
    estilo.configure("DiaBotonActivo.TLabel", background=c["borde"], foreground=c["texto"],
                     font=(familia, 12, "bold"), padding=(6, 0), anchor="center")
    estilo.configure("DiaMas.TLabel", background=c["superficie"], foreground=c["apagado"], font=(familia, 8))
    estilo.configure("DiaMasFuera.TLabel", background=c["superficie_alt"], foreground=c["apagado"], font=(familia, 8))
    estilo.configure("DiaCabecera.TLabel", background=c["fondo"], foreground=c["apagado"], font=negrita,
                     anchor="center")
    for nombre, fondo, letra in (("Pendiente", c["aviso_bg"], c["aviso_texto"]),
                                 ("Progreso", c["info_bg"], c["info_texto"]),
                                 ("Completada", c["ok_bg"], c["ok_texto"]),
                                 ("Vencida", c["error_bg"], c["error_texto"]),
                                 ("Aprobada", c["ok_bg"], c["ok_texto"]),
                                 ("Imposible", c["error_bg"], c["error_texto"]),
                                 ("Necesita", c["info_bg"], c["info_texto"]),
                                 ("En_curso", c["info_bg"], c["info_texto"]),
                                 ("Sin_notas", c["superficie_alt"], c["apagado"])):
        estilo.configure(f"Chip{nombre}.TLabel", background=fondo, foreground=letra, padding=(6, 1))
    recolorear_widgets_clasicos(raiz)


def recolorear_widgets_clasicos(raiz: tkinter.Misc) -> None:
    """Recolorea los widgets que no son ttk (Text, Canvas) y las etiquetas de las tablas.

    Los estilos de ttk se actualizan solos al cambiar de paleta, pero Text, Canvas y las etiquetas
    de fila de Treeview (par/impar, vencida...) guardan sus colores y hay que cambiarlos a mano.

    Args:
        raiz (tkinter.Misc): widget desde el que se recorren todos los descendientes.
    """
    c = paleta()
    for widget in _descendientes(raiz):
        if isinstance(widget, tkinter.Text):
            widget.configure(background=c["superficie"], foreground=c["texto"], insertbackground=c["texto"],
                             selectbackground=c["primario"], selectforeground=c["sobre_primario"],
                             highlightbackground=c["borde"], highlightcolor=c["primario"],
                             highlightthickness=1, relief="flat", borderwidth=0, padx=6, pady=6)
        elif isinstance(widget, tkinter.Canvas):
            widget.configure(background=c[getattr(widget, "color_de_fondo", "superficie")], highlightthickness=0)
        elif isinstance(widget, ttk.Treeview):
            widget.tag_configure("par", background=c["superficie"])
            widget.tag_configure("impar", background=c["superficie_alt"])
            widget.tag_configure("vencida", foreground=c["error"])
            widget.tag_configure("completada", foreground=c["apagado"])
            widget.tag_configure("aprobada", foreground=c["ok"])
            widget.tag_configure("riesgo", foreground=c["error"])
            widget.tag_configure("final", background=c["borde"], foreground=c["texto"])


def _descendientes(widget: tkinter.Misc):
    """Recorre un widget y todos sus hijos, nietos, etc."""
    yield widget
    for hijo in widget.winfo_children():
        yield from _descendientes(hijo)
