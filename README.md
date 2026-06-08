# TicketAI: Sistema de Gestión y Extracción Automática de Tickets

Plataforma integral basada en microservicios para la digitalización y gestión de gastos mediante Inteligencia Artificial. El sistema automatiza la extracción de datos clave de tickets y facturas (empresa, CIF, importes, fechas) utilizando modelos avanzados de procesamiento de documentos, facilitando el control financiero tanto personal como en grupos supervisados.

## Descripción General

TicketAI es un ecosistema diseñado para simplificar la gestión de gastos. El flujo principal comienza con la subida de una imagen de un ticket, la cual es procesada por un microservicio de IA que devuelve los datos estructurados. Estos datos se almacenan en un backend robusto que permite la gestión de usuarios, roles (Usuario/Supervisor) y la creación de grupos de trabajo para la validación y seguimiento de gastos.

- **¿Qué hace?**: Digitaliza documentos físicos, extrae información contable automáticamente y permite la gestión centralizada de los mismos.
- **Entradas principales**: Archivos de imagen (JPG, PNG) enviados a través del servicio de inferencia.
- **Salidas esperadas**: 
  - Datos estructurados en formato JSON (empresa, total, fecha, número de factura, CIF, IGIC, base imponible).
  - Imagen anotada con las entidades detectadas resaltadas visualmente.
- **Caso de uso**: Orientado a la automatización de notas de gastos corporativas, donde los empleados suben sus tickets y los supervisores validan la información de forma agrupada.

## Requisitos de Instalación

Para asegurar el funcionamiento óptimo del proyecto, se recomiendan los siguientes requisitos:

- **Hardware**: 
  - **GPU**: NVIDIA con soporte CUDA (mínimo 4GB VRAM) altamente recomendada para la inferencia de LayoutLMv3.
  - **RAM**: Mínimo 8GB (recomendado 16GB) debido al consumo de los modelos de Deep Learning.
- **Software y Versiones**:
  - **Python**: 3.10 o superior.
  - **Docker**: v24.0.5 o superior.
  - **Docker Compose**: v2.20.0 o superior.
  - **Sistema Operativo**: Linux (Ubuntu 22.04 recomendado) o Windows con WSL2.

## Estructura del Repositorio

```text
ProyectoTFG/
├── backend/                # Microservicio principal (Django + DRF)
│   ├── backend/            # Configuración del proyecto Django
│   ├── tickets/            # Aplicación para gestión de tickets y lógica de extracción
│   ├── users/              # Aplicación para gestión de perfiles y grupos
│   ├── manage.py           # Script de gestión de Django
│   ├── requirements.txt    # Dependencias del backend
│   └── Dockerfile          # Definición del contenedor del backend
├── FastApi_main.py         # Punto de entrada del microservicio de IA (FastAPI)
├── docker-compose.yml      # Orquestación de servicios (DB, API, Backend, Web)
├── .env                    # Variables de entorno (necesario configurar)
└── README.md               # Documentación del proyecto
```

## Instalación y Funcionamiento

1. **Clonar el repositorio**:
   ```bash
   git clone <url-del-repositorio>
   cd ProyectoTFG
   ```

2. **Configurar variables de entorno**:
   Crea un archivo `.env` en el directorio `backend/` basándote en los valores requeridos en `settings.py` (Cloudinary, Email, DB, etc.).

3. **Configurar el modelo de IA**:
   El microservicio de IA requiere los pesos del modelo LayoutLMv3 entrenado. Asegúrate de que la ruta `MODEL_PATH` en `FastApi_main.py` apunte al directorio correcto o ajusta el archivo para que cargue desde una carpeta local del proyecto (p. ej., `./models/BestModel`).

4. **Levantar el sistema con Docker**:
   ```bash
   docker-compose up --build
   ```
   Este comando levantará los servicios de base de datos (PostgreSQL), el microservicio de IA, el backend de Django y el frontend.

5. **Acceso**:
   - Backend API: `http://localhost:8000`
   - Frontend: `http://localhost` (según configuración de Nginx en Docker)
   - FastAPI (IA): `http://localhost:8002`

## Información sobre el Deploy

El despliegue está optimizado para entornos de contenedores utilizando **Docker Compose**. 

- **Almacenamiento**: Se utiliza **Cloudinary** para el manejo de archivos multimedia (imágenes de tickets y avatares), garantizando persistencia fuera del contenedor.
- **Base de Datos**: PostgreSQL 15 configurado con volúmenes persistentes.
- **Producción**: 
  - Se recomienda el uso de un servidor con soporte para **NVIDIA Container Toolkit** si se desea aprovechar la aceleración por GPU.
  - Cambiar `DEBUG=False` en las variables de entorno de Django.
  - Configurar `ALLOWED_HOSTS` y `CORS_ALLOWED_ORIGINS` con los dominios definitivos.
  - Configurar `REST_AUTH` para usar cookies seguras (`JWT_AUTH_SECURE=True`) si se dispone de HTTPS.
