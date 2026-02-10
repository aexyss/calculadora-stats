# Calculadora de Estadística (CLI)

Herramienta personal en Python para calcular estadísticos descriptivos y realizar
baremación básica desde la terminal.

Este proyecto nació por una necesidad práctica: automatizar cálculos que hago
con frecuencia (media, varianza, Z, T, puntos de corte) sin depender de interfaces
gráficas como Excel o Jamovi, que para este uso puntual me resultaban más lentas
u obtusas de lo necesario.

No pretende ser un reemplazo de software estadístico completo, sino una utilidad
ligera, directa y transparente.

---

## Qué hace
- Media, mediana y moda  
- Varianza y desviación estándar (muestral)  
- Puntuaciones Z y T  
- Puntos de corte:
  - Cuartiles
  - Deciles
  - Eneatipos (stanines)
- Asignación de categoría por sujeto
- Exportación de resultados a CSV

---

## Uso

```bash
python3 calculadora_stats.py
