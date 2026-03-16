Knife 🔪

Knife es una herramienta de escritorio minimalista que funciona como una "navaja suiza" directamente en el menú contextual de tu sistema operativo (click derecho).

Inspirado en la simplicidad de utilidades de sistema y el poder de aislamiento de plataformas como Pinokio, Knife te permite ejecutar scripts pesados (modelos de IA locales, utilidades FFmpeg, automatizaciones) sin necesidad de abrir interfaces gráficas complejas ni lidiar con la terminal.

🎯 El Problema

Levantar una interfaz web entera (como ComfyUI o Automatic1111) o abrir un editor de video pesado solo para remover el fondo de una imagen o extraer el audio de un MP4 es lento e ineficiente.

💡 La Solución

Knife divide el problema en dos partes elegantes:

Knife Hub: Una interfaz limpia para descubrir, instalar y gestionar "Plugins" (flujos de trabajo).

Knife Core (CLI): Un ejecutable invisible y ultra-rápido escrito en Rust que se inyecta en el menú de Windows/OS. Ejecuta los plugins seleccionados en entornos totalmente aislados (sandboxed).

✨ Características Principales

Integración Nativa Cero-Fricción: Opciones dinámicas en el menú contextual del explorador de archivos.

Aislamiento Absoluto: Cada plugin vive en su propio entorno virtual (venv). Las dependencias masivas (como PyTorch) de un plugin jamás romperán las de otro.

Instalación en 1 Click: Un repositorio comunitario para instalar workflows complejos sin tocar la línea de comandos.

UX Transparente: Notificaciones nativas y retroalimentación visual no intrusiva mientras los procesos pesados corren de fondo.

📚 Documentación

Product Requirements Document (PRD)

Arquitectura del Sistema

Sistema de Plugins

Roadmap de Desarrollo