import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk

PEACH_BG = "#FFE8D6"
PEACH_PANEL = "#FFD7BA"
PEACH_BUTTON = "#FFBE98"
PEACH_HOVER = "#FFA877"
TEXT_COLOR = "#5C3D2E"
FONT_MAIN = ("Arial", 9, "bold")

INITIAL_WIDTH = 900
INITIAL_HEIGHT = 550
MIN_CANVAS_WIDTH = 400
MIN_CANVAS_HEIGHT = 250
MAX_UNDO = 50

root = tk.Tk()
root.title("My Paint Application")
root.geometry("1100x820")
root.minsize(650, 520)
root.configure(bg=PEACH_BG)

current_color = "black"
brush_size = 5
brush_size_var = tk.IntVar(value=5)
tool = "brush"
fill_shapes = False

start_x = start_y = None
last_x = last_y = None
preview_shape = None
stroke_before = None
undo_stack = []

canvas_image = None
resize_job = None
is_resizing = False

toolbar = tk.Frame(root, bg=PEACH_PANEL, padx=7, pady=7)
toolbar.pack(side="top", padx=10, pady=(10, 4), fill="x")

options = tk.Frame(root, bg=PEACH_PANEL, padx=8, pady=6)
options.pack(side="top", padx=10, pady=4, fill="x")

tool_status = tk.Label(
    root, text="Active Tool: Brush",
    bg=PEACH_BG, fg=TEXT_COLOR,
    font=("Arial", 9, "italic")
)
tool_status.pack(side="bottom", pady=(2, 7))

canvas_frame = tk.Frame(root, bg=PEACH_BUTTON, padx=4, pady=4)
canvas_frame.pack(
    side="top", padx=12, pady=7,
    fill="both", expand=True
)

canvas = tk.Canvas(
    canvas_frame,
    bg="white",
    cursor="cross",
    highlightthickness=0
)
canvas.pack(fill="both", expand=True)

# Backing image dimensions follow the actual canvas dimensions.
image = Image.new("RGB", (INITIAL_WIDTH, INITIAL_HEIGHT), "white")
draw = ImageDraw.Draw(image)

def refresh_canvas():
    """Display the current backing image on the visible canvas."""
    global canvas_image

    canvas.delete("all")
    canvas_image = ImageTk.PhotoImage(image)
    canvas.create_image(0, 0, anchor="nw", image=canvas_image)


def resize_backing_image(new_width, new_height):
    """Resize the backing image while preserving existing artwork."""
    global image, draw

    new_width = max(MIN_CANVAS_WIDTH, int(new_width))
    new_height = max(MIN_CANVAS_HEIGHT, int(new_height))

    if image.size == (new_width, new_height):
        return

    resized = image.resize(
        (new_width, new_height),
        Image.Resampling.LANCZOS
    )
    image = resized
    draw = ImageDraw.Draw(image)


def handle_canvas_resize(event):
    """
    Resize the drawing image after the canvas settles.
    A short delay avoids repeatedly resampling during window dragging.
    """
    global resize_job

    if event.width < 2 or event.height < 2:
        return

    if resize_job is not None:
        root.after_cancel(resize_job)

    resize_job = root.after(
        120,
        lambda w=event.width, h=event.height: apply_canvas_resize(w, h)
    )


def apply_canvas_resize(width, height):
    global resize_job
    resize_job = None
    resize_backing_image(width, height)
    refresh_canvas()

def save_undo_state(snapshot=None):
    undo_stack.append(snapshot.copy() if snapshot is not None else image.copy())
    if len(undo_stack) > MAX_UNDO:
        undo_stack.pop(0)


def undo():
    global image, draw, preview_shape, stroke_before

    if not undo_stack:
        messagebox.showinfo("Undo", "There is no action to undo.")
        return

    image = undo_stack.pop()
    draw = ImageDraw.Draw(image)
    preview_shape = None
    stroke_before = None
    refresh_canvas()

def set_color(color):
    global current_color
    current_color = color
    color_button.config(bg=color, activebackground=color)


def choose_color():
    selected = colorchooser.askcolor(title="Choose a color")
    if selected and selected[1]:
        set_color(selected[1])
        set_tool("brush")


def set_quick_color(color):
    set_color(color)
    set_tool("brush")


def set_tool(selected_tool):
    global tool
    tool = selected_tool
    tool_status.config(text=f"Active Tool: {tool.title()}")


def change_brush_size(value=None):
    global brush_size
    if value is None:
        value = brush_size_var.get()
    brush_size = max(1, min(100, int(round(float(value)))))
    size_value.config(text=f"{brush_size}px")


def set_brush_size(value):
    brush_size_var.set(max(1, min(100, int(value))))
    change_brush_size(brush_size_var.get())


def toggle_fill():
    global fill_shapes
    fill_shapes = not fill_shapes
    fill_button.config(text=f"Fill: {'ON' if fill_shapes else 'OFF'}")

def triangle_points(x1, y1, x2, y2):
    return [((x1 + x2) / 2, y1), (x2, y2), (x1, y2)]


def preview_shape_drawing(event):
    global preview_shape

    if preview_shape is not None:
        canvas.delete(preview_shape)
        preview_shape = None

    if tool == "line":
        preview_shape = canvas.create_line(
            start_x, start_y, event.x, event.y,
            fill=current_color, width=brush_size
        )
    elif tool == "rectangle":
        preview_shape = canvas.create_rectangle(
            start_x, start_y, event.x, event.y,
            outline=current_color, width=brush_size,
            fill=current_color if fill_shapes else ""
        )
    elif tool == "oval":
        preview_shape = canvas.create_oval(
            start_x, start_y, event.x, event.y,
            outline=current_color, width=brush_size,
            fill=current_color if fill_shapes else ""
        )
    elif tool == "triangle":
        preview_shape = canvas.create_polygon(
            triangle_points(start_x, start_y, event.x, event.y),
            outline=current_color, width=brush_size,
            fill=current_color if fill_shapes else ""
        )
def start_drawing(event):
    global start_x, start_y, last_x, last_y, stroke_before, preview_shape

    # Clamp mouse coordinates to the backing image bounds.
    x = max(0, min(image.width - 1, event.x))
    y = max(0, min(image.height - 1, event.y))

    start_x = last_x = x
    start_y = last_y = y
    stroke_before = image.copy()
    preview_shape = None


def draw_brush_segment(x1, y1, x2, y2, color):
    radius = (brush_size - 1) / 2
    draw.line((x1, y1, x2, y2), fill=color, width=brush_size)

    if brush_size > 1:
        draw.ellipse(
            (x1-radius, y1-radius, x1+radius, y1+radius),
            fill=color
        )
        draw.ellipse(
            (x2-radius, y2-radius, x2+radius, y2+radius),
            fill=color
        )


def draw_motion(event):
    global last_x, last_y

    x = max(0, min(image.width - 1, event.x))
    y = max(0, min(image.height - 1, event.y))

    if tool in ("brush", "eraser"):
        color = "white" if tool == "eraser" else current_color
        draw_brush_segment(last_x, last_y, x, y, color)
        last_x, last_y = x, y
        refresh_canvas()
    else:
        preview_shape_drawing(event)


def finish_drawing(event):
    global draw, preview_shape, stroke_before

    if stroke_before is None:
        return

    save_undo_state(stroke_before)

    x = max(0, min(image.width - 1, event.x))
    y = max(0, min(image.height - 1, event.y))

    if tool in ("brush", "eraser"):
        color = "white" if tool == "eraser" else current_color
        radius = (brush_size - 1) / 2

        if brush_size == 1:
            draw.point((start_x, start_y), fill=color)
        else:
            draw.ellipse(
                (start_x-radius, start_y-radius,
                 start_x+radius, start_y+radius),
                fill=color
            )

    elif tool == "line":
        draw.line((start_x, start_y, x, y), fill=current_color, width=brush_size)
    elif tool == "rectangle":
        draw.rectangle(
            (start_x, start_y, x, y),
            outline=current_color, width=brush_size,
            fill=current_color if fill_shapes else None
        )
    elif tool == "oval":
        draw.ellipse(
            (start_x, start_y, x, y),
            outline=current_color, width=brush_size,
            fill=current_color if fill_shapes else None
        )
    elif tool == "triangle":
        draw.polygon(
            triangle_points(start_x, start_y, x, y),
            outline=current_color,
            fill=current_color if fill_shapes else None
        )

    preview_shape = None
    stroke_before = None
    refresh_canvas()

def clear_canvas():
    global image, draw, preview_shape, stroke_before

    if messagebox.askyesno(
        "Clear Canvas",
        "Are you sure you want to clear the entire canvas?"
    ):
        save_undo_state()
        image = Image.new("RGB", (max(1, canvas.winfo_width()),
                                 max(1, canvas.winfo_height())), "white")
        draw = ImageDraw.Draw(image)
        preview_shape = None
        stroke_before = None
        refresh_canvas()


def open_image():
    global image, draw, preview_shape, stroke_before

    path = filedialog.askopenfilename(
        title="Open Image",
        filetypes=[
            ("Image files", "*.png *.jpg *.jpeg *.bmp"),
            ("All files", "*.*")
        ]
    )
    if not path:
        return

    try:
        opened = Image.open(path).convert("RGB")
        target_size = (max(1, canvas.winfo_width()), max(1, canvas.winfo_height()))
        opened = opened.resize(target_size, Image.Resampling.LANCZOS)
        save_undo_state()
        image = opened
        draw = ImageDraw.Draw(image)
        preview_shape = None
        stroke_before = None
        refresh_canvas()
    except Exception as error:
        messagebox.showerror("Open Error", f"Could not open image:\n{error}")


def save_image():
    path = filedialog.asksaveasfilename(
        title="Save Drawing",
        defaultextension=".png",
        filetypes=[
            ("PNG Image", "*.png"),
            ("JPEG Image", "*.jpg"),
            ("Bitmap Image", "*.bmp")
        ]
    )
    if not path:
        return

    try:
        image.save(path)
        messagebox.showinfo(
            "Saved",
            f"Drawing saved successfully!\nImage size: {image.width} x {image.height}"
        )
    except Exception as error:
        messagebox.showerror("Save Error", f"Could not save image:\n{error}")

def make_button(parent, text, command):
    return tk.Button(
        parent, text=text, command=command,
        bg=PEACH_BUTTON, fg=TEXT_COLOR,
        activebackground=PEACH_HOVER,
        activeforeground=TEXT_COLOR,
        font=FONT_MAIN, relief="flat",
        padx=6, pady=5, cursor="hand2"
    )

color_button = make_button(toolbar, "Choose Color", choose_color)
color_button.pack(side="left", padx=2)

make_button(toolbar, "Brush", lambda: set_tool("brush")).pack(side="left", padx=2)
make_button(toolbar, "Eraser", lambda: set_tool("eraser")).pack(side="left", padx=2)
make_button(toolbar, "Line", lambda: set_tool("line")).pack(side="left", padx=2)
make_button(toolbar, "Rectangle", lambda: set_tool("rectangle")).pack(side="left", padx=2)
make_button(toolbar, "Oval", lambda: set_tool("oval")).pack(side="left", padx=2)
make_button(toolbar, "Triangle", lambda: set_tool("triangle")).pack(side="left", padx=2)

fill_button = make_button(toolbar, "Fill: OFF", toggle_fill)
fill_button.pack(side="left", padx=2)

make_button(toolbar, "Undo", undo).pack(side="left", padx=2)
make_button(toolbar, "Clear", clear_canvas).pack(side="left", padx=2)
make_button(toolbar, "Open", open_image).pack(side="left", padx=2)
make_button(toolbar, "Save", save_image).pack(side="left", padx=2)

tk.Label(
    options, text="Quick Colors:",
    bg=PEACH_PANEL, fg=TEXT_COLOR, font=FONT_MAIN
).pack(side="left", padx=(3, 5))

for label, color, fg in [
    ("Black", "black", "white"),
    ("Red", "red", "white"),
    ("Blue", "blue", "white"),
    ("Green", "green", "white"),
    ("Yellow", "yellow", "black"),
    ("Purple", "purple", "white")
]:
    tk.Button(
        options, text=label,
        command=lambda selected=color: set_quick_color(selected),
        bg=color, fg=fg,
        activebackground=color, activeforeground=fg,
        font=FONT_MAIN, relief="flat",
        padx=7, pady=4, cursor="hand2"
    ).pack(side="left", padx=2)

tk.Label(
    options, text="Brush Size:",
    bg=PEACH_PANEL, fg=TEXT_COLOR, font=FONT_MAIN
).pack(side="left", padx=(12, 4))

size_value = tk.Label(
    options, text="5px",
    bg=PEACH_PANEL, fg=TEXT_COLOR,
    font=FONT_MAIN, width=5
)
size_value.pack(side="left", padx=3)

size_slider = tk.Scale(
    options, from_=1, to=100,
    variable=brush_size_var,
    resolution=1, orient="horizontal",
    command=change_brush_size,
    length=170, showvalue=False,
    bg=PEACH_PANEL, fg=TEXT_COLOR,
    troughcolor=PEACH_BUTTON,
    highlightthickness=0, sliderlength=18
)
size_slider.pack(side="left", padx=2)

make_button(options, "−", lambda: set_brush_size(brush_size - 1)).pack(side="left", padx=2)
make_button(options, "+", lambda: set_brush_size(brush_size + 1)).pack(side="left", padx=2)

size_slider.set(5)
change_brush_size(5)

canvas.bind("<Configure>", handle_canvas_resize)
canvas.bind("<Button-1>", start_drawing)
canvas.bind("<B1-Motion>", draw_motion)
canvas.bind("<ButtonRelease-1>", finish_drawing)

root.after(150, lambda: apply_canvas_resize(canvas.winfo_width(), canvas.winfo_height()))
root.mainloop()
