import tkinter as tk
from tkinter import ttk
import random
import string


# VENTANA PRINCIPAL

class menu(tk.Tk):
    """Contenedor principal para las diferentes vistas (Home, Juego, GameOver)."""
    def __init__(self):
        super().__init__()
        self.title("Juego de Letras")
        self.state("zoomed")

        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for view_class in (Homeview, Juego, game_over_view):
            view_instance = view_class(container, self)
            name = view_class.__name__
            self.frames[name] = view_instance
            view_instance.grid(row=0, column=0, sticky="nsew")

        self.show_frame("Homeview")

    def show_frame(self, name: str):
        # Detener el juego si volvemos al Home
        if name == "Homeview":
            self.frames["Juego"].detener_juego()
        
        frame = self.frames[name]
        frame.tkraise()


# MENÚ PRINCIPAL

class Homeview(ttk.Frame):
    """Vista inicial con reglas y botón de inicio."""
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        main_frame = ttk.Frame(self)
        main_frame.grid(row=0, column=0)

        ttk.Label(
            main_frame,
            text="BIENVENIDO A MI JUEGO DE LETRAS",
            font=("Helvetica", 22, "bold")
        ).pack(pady=40)

        info = (
            "REGLAS DEL JUEGO:\n\n"
            "- Oprime la tecla correspondiente antes de que caiga.\n"
            "- Pierdes vidas si un meteorito toca el suelo.\n"
            "- Si llegas a 0 vidas → GAME OVER."
        )
        ttk.Label(main_frame, text=info, font=("Helvetica", 14), justify=tk.LEFT).pack(pady=40)

        ttk.Button(
            main_frame,
            text="Iniciar Juego",
            command=self.iniciar_juego
        ).pack(pady=20)

    def iniciar_juego(self):
        """Prepara e inicia el juego en la vista Juego."""
        juego = self.controller.frames["Juego"]
        juego.inicializar_juego()
        self.controller.show_frame("Juego")



# JUEGO PRINCIPAL

class Juego(ttk.Frame):
    """Lógica principal del juego: movimiento, puntuación y tiempo."""
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self.juego_activo = False
        self.after_ids = {} 
        

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        game_frame = ttk.Frame(self)
        game_frame.grid(row=0, column=0, padx=10, pady=10)

        ttk.Label(game_frame, text="Juego de Letras", font=("Helvetica", 16, "bold")).pack()
        self.canvas = tk.Canvas(game_frame, width=900, height=550, bg="black")
        self.canvas.pack()
        
        self.info = ttk.Label(game_frame, text="Puntos: 0   Vidas: 3", font=("Arial", 14))
        self.info.pack(pady=5)
        self.timer_label = ttk.Label(game_frame, text="Tiempo: 60", font=("Arial", 14))
        self.timer_label.pack(pady=5)
        
        ttk.Button(
            game_frame,
            text="Volver al Menú",
            command=lambda: controller.show_frame("Homeview")
        ).pack(pady=10)

        self.inicializar_variables()


    def inicializar_variables(self):
        """Establece las variables del juego a sus valores iniciales."""
        self.meteoritos = {}
        self.velocidad = 2.0
        self.spawn_rate_ms = 1200 
        self.puntos = 0
        self.vidas = 3
        self.tiempo_total = 60
        self.tiempo = self.tiempo_total
        self.last_difficulty_update = self.tiempo_total 


    def detener_juego(self):
        """Detiene toda la lógica del juego (afters, bindings) y limpia el canvas."""
        self.juego_activo = False

        for key in list(self.after_ids.keys()):
            try:
                self.after_cancel(self.after_ids[key])
            except:
                pass
            del self.after_ids[key]

        self.controller.unbind("<Key>")

        self.meteoritos.clear()
        self.canvas.delete("all")


    def inicializar_juego(self):
        """Prepara y arranca el ciclo de juego."""
        self.detener_juego()
        self.inicializar_variables()
        self.juego_activo = True
        self.actualizar_ui()
        self.controller.bind("<Key>", self.pulsar_tecla)


        self.iniciar_generador()
        self.iniciar_movimiento()
        self.iniciar_timer()


    def actualizar_ui(self):

        self.info.config(text=f"Puntos: {self.puntos}   Vidas: {self.vidas}")
        self.timer_label.config(text=f"Tiempo: {max(0, self.tiempo)}")



    # GENERADOR

    def iniciar_generador(self):

        if not self.juego_activo: return

        letra = random.choice(string.ascii_lowercase)
        x = random.randint(20, 880)
        
        # Crear meteorito
        mid = self.canvas.create_text(x, 0, text=letra, fill="white", font=("Arial", 28))
        self.meteoritos[mid] = letra
        
        self.after_ids['generar'] = self.after(self.spawn_rate_ms, self.iniciar_generador)

    # MOVIMIENTO

    def iniciar_movimiento(self):
        """Programa la función mover_tick cada 50ms."""
        if not self.juego_activo: return
        self.mover_tick()
        self.after_ids['mover'] = self.after(50, self.iniciar_movimiento)

    def mover_tick(self):
        """Mueve los meteoritos y comprueba si han caído."""
        borrar = []
        for mid in list(self.meteoritos.keys()): 
            self.canvas.move(mid, 0, self.velocidad)
            
            try:
                
                if self.canvas.coords(mid)[1] > 550:
                    borrar.append(mid)
                    self.vidas -= 1
            except ValueError:
                continue 

        for mid in borrar:
            if mid in self.meteoritos:
                self.canvas.delete(mid)
                del self.meteoritos[mid]

        self.actualizar_ui()

        if self.vidas <= 0:
            self.game_over()


    def iniciar_timer(self):

        if not self.juego_activo: return
        
        self.tiempo -= 1
        self.check_dificultad()
        self.actualizar_ui()

        if self.tiempo <= 0:
            self.reiniciar_ciclo()
        else:
            self.after_ids['timer'] = self.after(1000, self.iniciar_timer)

    def check_dificultad(self):
        """Aumenta la velocidad y la tasa de aparición cada 10 segundos."""
        if self.tiempo % 10 == 0 and self.tiempo != self.last_difficulty_update:
            self.velocidad += 0.4
            
            if self.spawn_rate_ms > 250:
                self.spawn_rate_ms -= 50
            
            self.last_difficulty_update = self.tiempo


    def reiniciar_ciclo(self):
 
        velocidad_actual = self.velocidad
        spawn_rate_actual = self.spawn_rate_ms
        
        self.detener_juego() 
        self.inicializar_variables()
        
        # Restaurar dificultad (simplificación)
        self.velocidad = velocidad_actual
        self.spawn_rate_ms = spawn_rate_actual

        self.juego_activo = True
        self.actualizar_ui()
        self.controller.bind("<Key>", self.pulsar_tecla)

        self.iniciar_generador()
        self.iniciar_movimiento()
        self.iniciar_timer()

    # ----------------------------------------------------
    # TECLAS
    # ----------------------------------------------------
    def pulsar_tecla(self, event):
        """Busca y elimina el primer meteorito que coincida con la tecla oprimida."""
        if not self.juego_activo: return

        letra = event.char.lower()

        try:
            mid_a_eliminar = next(
                mid for mid, l in self.meteoritos.items() if l == letra
            )
        except StopIteration:
            return 
        
        self.canvas.delete(mid_a_eliminar)
        del self.meteoritos[mid_a_eliminar]
        
        self.puntos += 1
        self.actualizar_ui()

    # ----------------------------------------------------
    # GAME OVER
    # ----------------------------------------------------
    def game_over(self):
        """Finaliza el juego y muestra la pantalla de Game Over."""
        self.detener_juego()

        go = self.controller.frames["game_over_view"]
        go.actualizar_puntaje(self.puntos)
        self.controller.show_frame("game_over_view")


# =====================================================
# GAME OVER VIEW
# =====================================================
class game_over_view(ttk.Frame):
    """Vista de fin de juego que muestra el puntaje."""
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        # Configuración de Centrado
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        main_frame = ttk.Frame(self)
        main_frame.grid(row=0, column=0)

        # UI
        self.label_title = ttk.Label(main_frame, text="GAME OVER", font=("Arial", 36, "bold"), foreground="red")
        self.label_title.pack(pady=40)

        self.label_score = ttk.Label(main_frame, text="Puntaje: 0", font=("Arial", 22))
        self.label_score.pack(pady=20)

        ttk.Button(
            main_frame,
            text="Reiniciar Juego",
            command=self.reiniciar_desde_gameover
        ).pack(pady=10)

        ttk.Button(
            main_frame,
            text="Volver al Menú",
            command=lambda: controller.show_frame("Homeview")
        ).pack(pady=10)

        ttk.Button(main_frame, text="Salir", command=self.controller.destroy).pack(pady=10)

    def actualizar_puntaje(self, puntos):
        self.label_score.config(text=f"Puntaje: {puntos}")

    def reiniciar_desde_gameover(self):
        """Reinicia el juego y cambia a la vista de juego."""
        juego = self.controller.frames["Juego"]
        juego.inicializar_juego()
        self.controller.show_frame("Juego")


if __name__ == "__main__":
    menu().mainloop()