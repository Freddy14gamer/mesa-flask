# Mesa | Cola de soporte con prioridad por espera

Cuando llegan incidencias urgentes todo el día, una solicitud pequeña puede pasar horas olvidada. Mesa ordena los casos por prioridad y tiempo de espera y registra los minutos hasta la resolución.

## Probar en local

Con Python 3.14, desde la raíz del proyecto en macOS o Linux, ejecuta lo siguiente.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

Abre [Mesa](http://127.0.0.1:5055), crea casos de diferentes prioridades y resuelve uno. Refresca para recalcular la espera. Los datos se guardan en SQLite dentro de `instance/`.

## Cómo decide el orden

Cada nivel aporta cuatro puntos y cada hora completa de espera añade uno. Un caso de prioridad baja con nueve horas suma 13 y supera a uno recién llegado de prioridad alta con 12. En un empate gana el más antiguo. Es una regla de demostración configurable en la consulta SQL.

[Las pruebas](test_app.py) usan un reloj simulado para comprobar la espera sin aguardar nueve horas. También validan el cierre único, la protección de formularios y el escape de HTML. La interfaz está pensada para un operador local, sin cuentas de usuario. La sesión se renueva al reiniciar el proceso.
