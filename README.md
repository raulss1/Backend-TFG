# DataTicket - Backend API

<div align="center">

[![ULPGC](https://img.shields.io/badge/ULPGC-TFG%202025--2026-004B97)](https://www.ulpgc.es/)
[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Supported-2496ED?logo=docker)](https://www.docker.com/)
[![CI](https://github.com/raulss1/Backend-TFG/actions/workflows/ci.yml/badge.svg)](https://github.com/raulss1/Backend-TFG/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**DataTicket** es una plataforma integral para la digitalización y auditoría de gastos, combinando el procesamiento de lenguaje natural y visión artificial (LayoutLMv3) para la extracción automática de datos a partir de tickets y facturas.

</div>

---

## Trabajo de Fin de Grado (TFG)

Este repositorio contiene el código fuente del siguiente **Trabajo de Fin de Grado (TFG)**:

> **Sistema de digitalización y gestión automatizada de tickets mediante Inteligencia Artificial**

| | |
|---|---|
| **Universidad** | [Universidad de Las Palmas de Gran Canaria (ULPGC)](https://www.ulpgc.es/) |
| **Titulación** | Grado en Ingeniería Informática |
| **Escuela** | Escuela de Ingeniería Informática (EII) |
| **Curso académico** | 2025–2026 |

### Autor

| Nombre | GitHub |
|------|--------|
| Raúl Sánchez | https://github.com/raulss1 |

### Tutores

| Nombre |
|------|
| Nelson Monzón López |
| Ilie Cordero |

---

Servidor backend y núcleo transaccional de la plataforma DataTicket. Este repositorio contiene la API RESTful encargada de la lógica de negocio, el control de acceso y la persistencia de datos del sistema de digitalización de gastos. Su función principal es actuar como orquestador seguro entre las interfaces de cliente (Web/Android), el proveedor de almacenamiento multimedia y el módulo de Inteligencia Artificial.

## Descripción General

Desarrollada con Django y Django REST Framework (DRF), esta API actúa como el puente central de la arquitectura de la plataforma. En lugar de procesar los modelos neuronales directamente, el backend gestiona de forma segura el ciclo de vida de la información a través de las siguientes responsabilidades clave:

- **Autenticación y Control de Acceso:** Gestión del registro de usuarios y control de sesiones sin estado mediante JSON Web Tokens (JWT). Para maximizar la seguridad contra ataques XSS, los tokens se transportan de forma exclusiva a través de HttpOnly Cookies.
- **Gestión Documental y Orquestación:** Exposición de endpoints para la recepción segura de archivos multimedia (`multipart/form-data`). La API intercepta la imagen, delega su almacenamiento en la nube (Cloudinary) para aligerar la carga del servidor, y coordina la petición al módulo de IA para recibir el JSON estructurado con la información del ticket.
- **Persistencia y Lógica Relacional:** Mapeo y almacenamiento de los datos extraídos en una base de datos PostgreSQL. Administra entidades complejas como perfiles de usuario extendidos, solicitudes de elevación de privilegios (Role Requests) e invitaciones a grupos de trabajo.
- **Motor Analítico Ligero:** En lugar de enviar grandes volúmenes de datos en crudo al cliente, la API cuenta con endpoints específicos que utilizan funciones de agregación del ORM de Django (como `Sum`). Esto permite calcular totales mensuales, segmentación por empresas y gastos por equipo directamente en la base de datos, entregando respuestas JSON altamente optimizadas para renderizar los dashboards.

## Requisitos

- **Con Docker (recomendado):** Docker 24+ y Docker Compose v2.
- **Sin Docker:** Python 3.11 y PostgreSQL 15.
- **Servicios externos:** una cuenta de [Cloudinary](https://cloudinary.com/) (imágenes), una cuenta SMTP para los emails de verificación (p. ej. Gmail con contraseña de aplicación) y el microservicio de IA (ver más abajo).

> El modelo LayoutLMv3 **no** se ejecuta en este backend, sino en un microservicio aparte. Los requisitos de GPU (NVIDIA con CUDA, ≥ 4 GB de VRAM) y de RAM (≥ 8 GB, recomendados 16 GB) aplican a ese servicio, no a la API.

## Estructura del repositorio

```text
Backend-TFG/
├── backend/                 # Configuración del proyecto Django
│   ├── settings.py          # Configuración (lee las variables de .env)
│   └── settings_test.py     # Configuración aislada para los tests
├── tickets/                 # App de tickets: subida, extracción con IA y estadísticas
├── users/                   # App de usuarios: perfiles, roles, grupos e invitaciones
├── tests/                   # Tests de la API (pytest)
├── manage.py
├── requirements.txt         # Dependencias de la API
├── requirements-dev.txt     # Dependencias de desarrollo y tests
├── Dockerfile               # Imagen de la API
├── docker-compose.yml       # PostgreSQL + API
└── .env.example             # Plantilla de variables de entorno
```

## Instalación y puesta en marcha

### 1. Clonar el repositorio

```bash
git clone https://github.com/raulss1/Backend-TFG.git
cd Backend-TFG
```

### 2. Configurar las variables de entorno

Copia la plantilla a un archivo `.env` **en la raíz del repositorio** (junto a `manage.py` y `docker-compose.yml`) y rellena los valores:

```bash
cp .env.example .env
```

`.env.example` documenta todas las variables: clave de Django, base de datos, Cloudinary, email, URL del servicio de IA y URLs de los frontends. El archivo `.env` está en `.gitignore` y nunca debe subirse al repositorio.

> Para desarrollar sin servidor de correo, añade `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` y los emails de verificación se mostrarán en la consola.

### 3a. Arrancar con Docker Compose (recomendado)

```bash
docker compose up --build
```

Esto levanta PostgreSQL 15 y la API, espera a que la base de datos esté lista y aplica las migraciones automáticamente. La API queda disponible en `http://localhost:8000`.

Para crear un usuario administrador:

```bash
docker compose exec api python manage.py createsuperuser
```

Para parar los servicios: `docker compose down` (añade `-v` para borrar también los datos de la base de datos).

### 3b. Arrancar sin Docker

Con PostgreSQL en marcha y `DB_HOST=localhost` en `.env`:

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver localhost:8000
```

### 4. Microservicio de IA (FastAPI + LayoutLMv3)

La extracción de datos la hace un microservicio FastAPI con el modelo LayoutLMv3 que se ejecuta en un servidor con GPU. **Su código no forma parte de este repositorio.** El backend se comunica con él por HTTP a través de la variable `AI_SERVICE_URL`:

| Cómo se ejecuta la API | Valor de `AI_SERVICE_URL` |
|---|---|
| Sin Docker | `http://localhost:8002/predict/` |
| Con Docker Compose | `http://host.docker.internal:8002/predict/` |

En ambos casos se espera que el servicio de IA sea accesible en el puerto `8002` de la máquina local. Si el modelo corre en un servidor remoto, la forma más sencilla es un túnel SSH que redirija ese puerto local al puerto de la API de FastAPI en el servidor (`ssh -L 8002:localhost:8000 …`).

Contrato que espera el backend:

- **Petición:** `POST /predict/` con `multipart/form-data` y la imagen en el campo `file`.
- **Respuesta:**

  ```json
  {
    "status": "success",
    "data": {
      "company": "…", "cif": "…", "invoice_number": "…", "date": "…",
      "total": "…", "igic": "…", "base_amount": "…"
    },
    "annotated_image": "<imagen anotada en base64>"
  }
  ```

Si el servicio de IA no responde, el ticket se guarda igualmente con los campos vacíos para que el usuario pueda completarlos a mano.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Los tests usan una configuración propia (`backend/settings_test.py`) con SQLite en memoria, almacenamiento local y email en memoria, así que **no necesitan** PostgreSQL, Cloudinary, SMTP ni el servicio de IA. Se ejecutan automáticamente en cada push y pull request mediante GitHub Actions.

## Acceso a los servicios

| Servicio | URL |
|---|---|
| Backend API | `http://localhost:8000/api/` |
| Panel de administración de Django | `http://localhost:8000/admin/` |
| Microservicio de IA (FastAPI) | `http://localhost:8002` |

## Despliegue en producción

- **Almacenamiento:** las imágenes de tickets y avatares se guardan en **Cloudinary**, por lo que persisten fuera del contenedor.
- **Base de datos:** PostgreSQL 15 con volumen persistente (`postgres_data`).
- **Configuración** (todo mediante variables de entorno en `.env`):
  - `DEBUG=False`.
  - `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` y `CSRF_TRUSTED_ORIGINS` con los dominios definitivos (separados por comas).
  - Un `SECRET_KEY` largo y aleatorio, distinto del de desarrollo.
- **Pendiente de ajustar en `settings.py` si se dispone de HTTPS:** `JWT_AUTH_SECURE=True` en `REST_AUTH` y `ACCOUNT_DEFAULT_HTTP_PROTOCOL = "https"`.
- El contenedor usa el servidor de desarrollo de Django (`runserver`); para producción se recomienda sustituirlo por Gunicorn o Uvicorn.

## Licencia

Este proyecto se distribuye bajo la licencia [MIT](LICENSE).
