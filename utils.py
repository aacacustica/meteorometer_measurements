import logging
import os
import time
import yaml

from datetime import datetime,timedelta

def setup_logging(script_name, level=logging.INFO):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    log_dir = "log"
    full_path_log_dir = "/home/martin/Proyectos/meteorometer_measurements/logs"
    os.makedirs(full_path_log_dir, exist_ok=True)

    #log file 
    log_file = os.path.join(full_path_log_dir, f"{script_name}.log")
    

    logger = logging.getLogger(script_name)
    logger.setLevel(level)


    #keeping  console handler quiet
    logger.propagate = False

    # file handler overwrites the log file each time
    file_handler = logging.FileHandler(log_file, mode='w')
    file_formatter = logging.Formatter('%(asctime)s - %(filename)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)


    # preventing duplicate logs
    if logger.hasHandlers():
        logger.handlers.clear()


    logger.addHandler(file_handler)
    return logger



def siguiente_guardado(data_saving_period):

    ahora = datetime.now()

    objetivo = ahora.replace(hour = 23 , minute = 59 , second = 59 , microsecond = 0)

    match data_saving_period:
        case "day":
            if ahora >= objetivo: objetivo += timedelta(days=1)
        case "hour":
            if ahora >= objetivo: objetivo += timedelta(hours=1)
        case "minute":
            if ahora >= objetivo: objetivo += timedelta(minutes=1)

    return objetivo

def load_config():

    return yaml.safe_load("config.yaml")


def diferencia_proximo_guardado(data_saving_period):

    match data_saving_period:
        case "day":
            return timedelta(days=1)
        case "hour":
            return timedelta(hours=1)
        case "minute":
            return timedelta(minutes=1)
        case _:
            return KeyError
            