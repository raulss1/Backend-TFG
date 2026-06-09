# DataTicket - Backend API

<div align="center">

[![ULPGC](https://img.shields.io/badge/ULPGC-TFG%202025--2026-004B97)](https://www.ulpgc.es/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Supported-2496ED?logo=docker)](https://www.docker.com/)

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
│   ├── tickets/            # Aplicación para gestión de tickets y extracción
│   ├── users/              # Aplicación para gestión de perfiles y grupos
│   ├── manage.py           # Script de gestión de Django
│   ├── requirements.txt    # Dependencias del backend
│   └── Dockerfile          # Definición del contenedor del backend
├── FastApi_main.py         # Punto de entrada del microservicio de IA (FastAPI)
├── docker-compose.yml      # Orquestación de servicios (DB, API, IA, Web)
├── .env                    # Variables de entorno (necesario configurar)
└── README.md               # Documentación del proyecto
```

## Instalación y Funcionamiento

### 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd ProyectoTFG
```

### 2. Configurar variables de entorno

Crea un archivo `.env` en el directorio `backend/` con los valores requeridos 
para Cloudinary, base de datos, email y configuración de Django. 
Consulta `settings.py` para ver las claves necesarias.

### 3. Levantar el backend

```bash
cd backend
python manage.py runserver localhost:8000
```

La API REST quedará disponible en `http://localhost:8000`.

---

### 4. Levantar el microservicio de IA (FastAPI)

El modelo LayoutLMv3 se ejecuta en un servidor remoto con GPU. 
Los pasos para ponerlo en marcha son los siguientes:

#### 4.1. Conectar al servidor e iniciar el contenedor

```bash
ssh raulsanchez@<ip_servidor>
docker start -ai raulsanchez
```

#### 4.2. Navegar al directorio del proyecto e iniciar la API

Una vez dentro del contenedor, selecciona una GPU disponible e inicia el servidor:

```bash
cd opt/qaisc/home/raulsanchez/Layout/FastAPI
CUDA_VISIBLE_DEVICES=3 python main.py
```

> **Nota:** Sustituye `3` por el índice de la GPU disponible en ese momento. 
> Puedes consultar el estado de las GPUs con `nvidia-smi` antes de lanzar el proceso.

#### 4.3. Crear el túnel SSH

En tu **máquina local** (sin cerrar la sesión anterior), abre una nueva terminal 
y establece el túnel para redirigir el puerto de la API al entorno local:

```bash
ssh -L 8002:<ip_contenedor_docker>:8000 raulsanchez@<ip_servidor>
```

A partir de este momento, el microservicio de IA estará accesible localmente 
en `http://localhost:8002`, que es el endpoint que el backend de Django 
utiliza para delegar las peticiones de extracción.

---

## Acceso a los servicios

| Servicio        | URL                          |
|-----------------|------------------------------|
| Backend API     | `http://localhost:8000`      |
| FastAPI (IA)    | `http://localhost:8002`      |

## Información sobre el Deploy

El despliegue está optimizado para entornos de contenedores utilizando **Docker Compose**. 

- **Almacenamiento**: Se utiliza **Cloudinary** para el manejo de archivos multimedia (imágenes de tickets y avatares), garantizando persistencia fuera del contenedor.
- **Base de Datos**: PostgreSQL 15 configurado con volúmenes persistentes.
- **Producción**: 
  - Se recomienda el uso de un servidor con soporte para **NVIDIA Container Toolkit** si se desea aprovechar la aceleración por GPU.
  - Cambiar `DEBUG=False` en las variables de entorno de Django.
  - Configurar `ALLOWED_HOSTS` y `CORS_ALLOWED_ORIGINS` con los dominios definitivos.
  - Configurar `REST_AUTH` para usar cookies seguras (`JWT_AUTH_SECURE=True`) si se dispone de HTTPS.
