from queue import Queue, Empty
from tkinter import messagebox
import os
import tkinter as tk
import pandas as pd
import minimalmodbus
import serial
import time
import threading
import datetime
import logging

from PIL import Image, ImageTk
from utils import *


# +----------------------------------------------------------------------+ #
#   LOGGING                                                                #
# +----------------------------------------------------------------------+ #
logger = setup_logging('[Queries]')

# +----------------------------------------------------------------------+ #
#   iNICIALIZACIÓN DE BUS DE TRANSFERENCIA DE DATOS                        #
# +----------------------------------------------------------------------+ #

estacion = minimalmodbus.Instrument( "COM6", 1 , mode = minimalmodbus.MODE_RTU)

estacion.serial.baudrate    =  4800
estacion.serial.bytesize    =  8
estacion.serial.parity      =  serial.PARITY_NONE
estacion.serial.stopbits    =  1

estacion.clear_buffers_before_each_transaction = True
estacion.close_port_after_each_call = False
estacion.debug = True

# +----------------------------------------------------------------------+ #
#   iNICIALIZACIÓN DE VARIABLES DE GUARDADO DE DATOS                       #
# +----------------------------------------------------------------------+ #

fecha_val       =   int
velocidad_val   =   int
direccion_val   =   int
maximo_val      =   int

fecha_list      =   []
hora_list       =   []
velocidad_list  =   []
direccion_list  =   []
maximo_list     =   []

df_datos        =   pd.DataFrame()

# +----------------------------------------------------------------------+ #
#   INICIALIZACIÓN DE VARIABLES DE CONTROL                                 #
# +----------------------------------------------------------------------+ #

cola_ui                         =   Queue()
bloqueo_datos                   =   threading.Lock()
evento_parada                   =   threading.Event()
hilo_lectura                    =   None

estacion.serial.timeout         =   1.0
estacion.serial.write_timeout   =   1.0






hilo_lectura = None

def loggear_info(texto): logger.info(f"{texto} \n")
def loggear_warning(texto): logger.warning(f"{texto} \n")
def loggear_error(texto): logger.error(f"{texto} \n")
    


    

def lectura():

    print("Hilo de lectura iniciado")
    loggear_info("Conectando...")
    loggear_info("Esperando sensor...")

    while True:
        try:
            print("Leyendo registro 0...")
            loggear_info("Leyendo velocidad...")
            loggear_info("Leyendo registro 1...")
            loggear_info("Leyendo dirección...")
            loggear_info("Leyendo registro 2...")
            loggear_info("Leyendo valor máximo...")

            try:
                velocidad_val = estacion.read_register( 0 , 2 , functioncode=3)
            except Exception as e:
                mensaje = f"{type(error).__name__}: {e}"
                loggear_error(f"Error leyendo registro 0 : {mensaje}")
            
            try:
                direccion_val = estacion.read_register( 1 , 0 , functioncode=3)
            except Exception as e:
                mensaje = f"{type(error).__name__}: {e}"
                loggear_error(f"Error leyendo registro 1: {mensaje}")

            try:
                maximo_val = estacion.read_register( 2 , 2 , functioncode=3)
            except Exception as e:
                mensaje = f"{type(error).__name__}: {e}"
                loggear_error(f"Error leyendo registro 2: {mensaje}")

            loggear_info(f"Registro 0: {velocidad_val} ")
            loggear_info(f"Registro 1: {direccion_val}")
            loggear_info(f"Registro 2: {maximo_val}")

            fecha_actual    = datetime.datetime.now()
            fecha_val       = fecha_actual.strftime("%d/%m/%y")
            hora_val        = fecha_actual.strftime("%H:%M:%S")
            
            loggear_info(f"Fecha actual: {fecha_actual}")
            loggear_info(f"Fecha val: {fecha_val}")
            loggear_info(f"Hora val: {hora_val}")

            fecha_list.append(fecha_val)
            hora_list.append(hora_val)
            velocidad_list.append(velocidad_val)
            direccion_list.append(direccion_val)
            maximo_list.append(maximo_val)

            loggear_info("Número de lecturas:", len(fecha_list))
            loggear_info( f"{velocidad_val} m/s - Lecturas: {len(fecha_list)}" )
            loggear_info(f"{direccion_val} grados")
            
        except Exception as error:
            mensaje = f"{type(error).__name__}: {error}"

            loggear_error(f"ERROR DE LECTURA: {mensaje}")
            print(mensaje)

        try:
            muestreo = muestreo_var.get()

            if muestreo <= 0:
                muestreo = 1

        except tk.TclError:
            muestreo = 1

        time.sleep(muestreo)





def iniciar():
    global hilo_lectura

    if hilo_lectura is not None and hilo_lectura.is_alive():
        print("Ya existe un hilo de lectura activo")
        return

    hilo_lectura = threading.Thread(
        target=lectura,
        daemon=True
    )

    hilo_lectura.start()


def parar():
    evento_parada.set()


def exportar():
    # Copia los datos de forma segura
    with bloqueo_datos:
        datos = {
            "Fecha": fecha_list.copy(),
            "Hora": hora_list.copy(),
            "Velocidad": velocidad_list.copy(),
            "Direccion": direccion_list.copy(),
            "Velocidad_max": maximo_list.copy()
        }

    if not datos["Fecha"]:
        print("Sin datos, todavía no hay ninguna lectura para exportar")
        return

    df_datos = pd.DataFrame(datos)

    # Guarda el archivo junto al script
    directorio = os.path.dirname(os.path.abspath(__file__))
    ruta_excel = os.path.join(directorio, "Datos.xlsx")

    try:
        df_datos.to_excel(
            ruta_excel,
            index=False
        )

        print(f"Exportación completada \n Se exportaron {len(df_datos)} lecturas. \n\n{ruta_excel}")

    except PermissionError: print(f"No se pede guardar.")

        

    except Exception as error: print(f"Error de exportación: {error}")
        




def main():

    loggear_info(f"Puerto:          {estacion.serial.port} ")
    loggear_info(f"Baudios:         {estacion.serial.baudrate}" )
    loggear_info(f"Timeout real:    {estacion.serial.timeout}" )
    loggear_info(f"Write timeout:   {estacion.serial.write_timeout}" )
    loggear_info(f"Paridad:         {estacion.serial.parity}" )
    loggear_info(f"Stop bits:       {estacion.serial.stopbits}" )
