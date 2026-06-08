# DataTicket - Backend API

Servidor backend y núcleo transaccional de la plataforma DataTicket. Este repositorio contiene la API RESTful encargada de la lógica de negocio, el control de acceso y la persistencia de datos del sistema de digitalización de gastos. Su función principal es actuar como orquestador seguro entre las interfaces de cliente (Web/Android), el proveedor de almacenamiento multimedia y el módulo de Inteligencia Artificial.

## Descripción General

Desarrollada con Django y Django REST Framework (DRF), esta API actúa como el puente central de la arquitectura de la plataforma. En lugar de procesar los modelos neuronales directamente, el backend gestiona de forma segura el ciclo de vida de la información a través de las siguientes responsabilidades clave:

Autenticación y Control de Acceso: Gestión del registro de usuarios y control de sesiones sin estado mediante JSON Web Tokens (JWT). Para maximizar la seguridad contra ataques XSS, los tokens se transportan de forma exclusiva a través de HttpOnly Cookies.

Gestión Documental y Orquestación: Exposición de endpoints para la recepción segura de archivos multimedia (multipart/form-data). La API intercepta la imagen, delega su almacenamiento en la nube (Cloudinary) para aligerar la carga del servidor, y coordina la petición al módulo de IA para recibir el JSON estructurado con la información del ticket.

Persistencia y Lógica Relacional: Mapeo y almacenamiento de los datos extraídos en una base de datos PostgreSQL. Administra entidades complejas como perfiles de usuario extendidos, solicitudes de elevación de privilegios (Role Requests) e invitaciones a grupos de trabajo.

Motor Analítico Ligero: En lugar de enviar grandes volúmenes de datos en crudo al cliente, la API cuenta con endpoints específicos que utilizan funciones de agregación del ORM de Django (como Sum). Esto permite calcular totales mensuales, segmentación por empresas y gastos por equipo directamente en la base de datos, entregando respuestas JSON altamente optimizadas para renderizar los dashboards.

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

4. **Levantar el sistema**:
   ```bash
   python manage.py runserver localhost:8000
   ```
   Este comando levantará los servicios del backend pudiendo hacer uso de la API

5. **Acceso**:
   - Backend API: `http://localhost:8000`
   - Frontend: `http://localhost:4200`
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
