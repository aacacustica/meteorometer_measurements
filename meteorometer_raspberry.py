from queue import Queue
from pathlib import Path
import os
import pandas as pd
import minimalmodbus
import serial
import threading
from datetime import datetime,timedelta


from utils import *


# +----------------------------------------------------------------------+ #
#   LOGGING                                                                #
# +----------------------------------------------------------------------+ #
logger = setup_logging('Meteorometer')

# +----------------------------------------------------------------------+ #
#   CONFIG                                                                 #
# +----------------------------------------------------------------------+ #

config = load_config()

# +----------------------------------------------------------------------+ #
#   iNICIALIZACIÓN DE BUS DE TRANSFERENCIA DE DATOS                        #
# +----------------------------------------------------------------------+ #

nombre_interfaz             = config['device']['connection_name']
estacion = minimalmodbus.Instrument( nombre_interfaz, 1 , mode = minimalmodbus.MODE_RTU)

estacion.serial.baudrate    =  4800
estacion.serial.bytesize    =  8
estacion.serial.parity      =  serial.PARITY_NONE
estacion.serial.stopbits    =  1

estacion.clear_buffers_before_each_transaction = True
estacion.close_port_after_each_call = False
estacion.debug = False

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

INTERVALO_LECTURA = 1.0 #testing

# +----------------------------------------------------------------------+ #
#   FUNCIONES DE GENERACIÓN DE LOGS                                        #
# +----------------------------------------------------------------------+ #

def loggear_info(texto): logger.info(f"{texto} \n")
def loggear_warning(texto): logger.warning(f"{texto} \n")
def loggear_error(texto): logger.error(f"{texto} \n")
    
# +----------------------------------------------------------------------+ #
#   FUNCION DE LECTURA DE REGISTROS                                        #
# +----------------------------------------------------------------------+ #
def lectura():

    loggear_info("Hilo de lectura iniciado")

    while not evento_parada.is_set():

        velocidad_val = None
        direccion_val = None
        maximo_val = None

        try:
            velocidad_val = estacion.read_register(0,2,functioncode=3)
        except Exception as e:
            loggear_error(f"Error leyendo registro 0: "f"{type(e).__name__}: {e}")

        try:
            direccion_val = estacion.read_register(1,0,functioncode=3)
        except Exception as e:
            loggear_error(f"Error leyendo registro 1: "f"{type(e).__name__}: {e}")

        try:
            maximo_val = estacion.read_register(2,2,functioncode=3)
        except Exception as e:
            loggear_error(f"Error leyendo registro 2: "f"{type(e).__name__}: {e}")

        if (velocidad_val is not None and direccion_val is not None and maximo_val is not None):

            fecha_actual = datetime.now()
            fecha_val = fecha_actual.strftime("%d/%m/%y")
            hora_val = fecha_actual.strftime("%H:%M:%S")

            with bloqueo_datos:

                fecha_list.append(fecha_val)
                hora_list.append(hora_val)
                velocidad_list.append(velocidad_val)
                direccion_list.append(direccion_val)
                maximo_list.append(maximo_val)

                numero_lecturas = len(fecha_list)

            loggear_info(
                f"Lectura guardada. Total: {numero_lecturas}"
            )

        else:
            loggear_warning(
                "Lectura incompleta. No se almacena."
            )

        evento_parada.wait(INTERVALO_LECTURA)

    loggear_info("Hilo de lectura detenido")
            

# +----------------------------------------------------------------------+ #
#   FUNCION DE INICIACIÓN DEL HILO DE LECTURA                              #
# +----------------------------------------------------------------------+ #
def iniciar():

    global hilo_lectura

    if hilo_lectura is not None and hilo_lectura.is_alive(): return

    hilo_lectura = threading.Thread(  target=lectura, daemon=True,name="HiloLecturaModbus_Meteorology" )
    hilo_lectura.start()

# +----------------------------------------------------------------------+ #
#   FUNCION DE PARADA                                                      #
# +----------------------------------------------------------------------+ #
def parar():
    evento_parada.set()

# +----------------------------------------------------------------------+ #
#   FUNCION DE GUARDADO                                                    #
# +----------------------------------------------------------------------+ #
def exportar():

    with bloqueo_datos:
        cantidad_exportada = len(fecha_list)

        if cantidad_exportada == 0:
            logger.warning(f"Sin datos: todavía no hay lecturas para exportar")
            return False

        datos = {
            "Fecha":            fecha_list.copy(),
            "Hora":             hora_list.copy(),
            "Velocidad":        velocidad_list.copy(),
            "Direccion":        direccion_list.copy(),
            "Velocidad_max":    maximo_list.copy()
        }
    if not datos["Fecha"]:
        print("Sin datos, todavía no hay ninguna lectura para exportar")
        return False

    df_datos = pd.DataFrame(datos)

    # Guarda el archivo junto al script
    directorio = Path("/home/pi/data/meteorology")
    directorio.mkdir(parents=True, exist_ok=True)
    fecha = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_archivo = f"{fecha}_datos.xlsx"
    
    ruta_excel = os.path.join(directorio, nombre_archivo)

    try:
        df_datos.to_excel(
            ruta_excel,
            index=False
        )

        

    except PermissionError: 
        loggear_error(f"No se pede guardar.")
        return False

        

    except Exception as error: 
        loggear_error(f"Error de exportación: {error}")
        return False

    with bloqueo_datos:
        del fecha_list[:cantidad_exportada]
        del hora_list[:cantidad_exportada]
        del velocidad_list[:cantidad_exportada]
        del direccion_list[:cantidad_exportada]
        del maximo_list[:cantidad_exportada]

        loggear_info(f"Exportación completada \n Se exportaron {len(df_datos)} lecturas. \n\n{ruta_excel}")
        return True

        




def main():

    data_saving_period          = config['execution']['data_saving_interval']
    

    loggear_info(f"Puerto:          {estacion.serial.port} ")
    loggear_info(f"Baudios:         {estacion.serial.baudrate}" )
    loggear_info(f"Timeout real:    {estacion.serial.timeout}" )
    loggear_info(f"Write timeout:   {estacion.serial.write_timeout}" )
    loggear_info(f"Paridad:         {estacion.serial.parity}" )
    loggear_info(f"Stop bits:       {estacion.serial.stopbits}" )
    loggear_info(f"Saving data each:{data_saving_period}")
    loggear_info(f"Using interface: {nombre_interfaz}")


    proximo_guardado = siguiente_guardado(data_saving_period)
    intervalo_guardado = diferencia_proximo_guardado(data_saving_period)

    iniciar()

    try:

        while not evento_parada.is_set():
            # Ejecución donde se guardan datos
            ahora = datetime.now()
            if ahora >= proximo_guardado: 
                guardado_correcto = exportar()
                if guardado_correcto:
                    while proximo_guardado <= datetime.now(): proximo_guardado += intervalo_guardado
                
            evento_parada.wait(1.0)
            
    
    except KeyboardInterrupt:
        loggear_error(f"Interrupción por teclado.")
        evento_parada.set()
    except Exception as e:
        loggear_error(f"Error {e}")
        evento_parada.set()

if __name__ == "__main__":
    main()