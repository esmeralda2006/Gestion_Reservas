# Sistema de Gestión de Reservas e Incidencias

Bienvenido al Sistema Integrado de Gestión de Espacios y Materiales. Este sistema está diseñado para facilitar la administración y solicitud de recursos dentro de una organización, colegio o empresa, asegurando un control ordenado del inventario y evitando cruces de horarios.

A continuación, se detalla el funcionamiento completo de la aplicación, los módulos y los roles disponibles.

---

## 👥 Roles del Sistema

El sistema cuenta con dos roles principales, cada uno con diferentes niveles de acceso:

### 1. Administrador
Es el encargado de gestionar y administrar el sistema. Tiene control total sobre todos los módulos.
- **¿Qué puede hacer?**
  - Crear, editar, archivar (eliminar) y restaurar Espacios y Materiales.
  - Ver el inventario de elementos eliminados y recuperarlos si es necesario.
  - Ver todas las reservas hechas por cualquier usuario y decidir si las aprueba, rechaza o mantiene en pendiente.
  - Ver todas las incidencias reportadas.
  - Gestionar usuarios del sistema.

### 2. Solicitante
Es el usuario general que utiliza el sistema para acceder a los recursos.
- **¿Qué puede hacer?**
  - Ver el catálogo de espacios y materiales disponibles (activos).
  - Solicitar una reserva para una fecha y hora en específico (la reserva entrará en estado "pendiente" hasta que un administrador la apruebe).
  - Reportar incidencias (problemas, daños) sobre un espacio o material prestado.
  - Ver y gestionar su propio perfil.

---

## 🖥️ Pestañas y Módulos de la Aplicación

El menú principal contiene los siguientes apartados:

### 📊 Dashboard (Tablero Principal)
La pantalla de bienvenida donde el usuario puede ver un resumen rápido de su actividad, información general del sistema y accesos directos a las acciones más comunes, como crear una nueva reserva o reportar un problema.

### 🏢 Espacios
Este módulo es el catálogo de lugares físicos (ej. Salas de reuniones, auditorios, laboratorios).
- **Operaciones (Administrador):** Puede agregar un nuevo espacio, editar sus características (nombre, capacidad, ubicación), activarlo/desactivarlo o eliminarlo lógicamente.
- **Operaciones (Solicitante):** Puede ver la lista de espacios disponibles para consultar sus características.

### 📦 Materiales
El catálogo de recursos móviles o físicos (ej. Proyectores, portátiles, micrófonos).
- **Operaciones (Administrador):** Crear, editar, activar/desactivar o eliminar materiales. Además, puede gestionar el "Estado Físico" del material (Disponible, Prestado, Mantenimiento). *Nota: Si un material está Prestado o en Mantenimiento, no podrá ser reservado.*
- **Operaciones (Solicitante):** Visualizar el catálogo de materiales disponibles para préstamo.

### 📅 Reservas (Mis Reservas)
Aquí los usuarios solicitan y llevan el control del uso de los recursos.
- **Validaciones Inteligentes:** El sistema impide hacer reservas en el mismo espacio/material al mismo tiempo si ya existe una reserva aprobada o pendiente, evitando el doble agendamiento.
- **Operaciones:** 
  - Solicitar una nueva reserva seleccionando un Espacio y/o Material, además de fecha y horas de inicio/fin.
  - El solicitante solo ve sus propias reservas.
  - El administrador puede ver esta pestaña si también desea hacer reservas como usuario.

### 📋 Revisión Reservas (Solo Administrador)
Bandeja de entrada exclusiva para los administradores.
- **Operaciones:** Muestra una tabla con todas las reservas de los solicitantes. El administrador puede evaluarlas y cambiar su estado con un clic:
  - **Aprobar:** Autoriza el uso del recurso.
  - **Rechazar:** Niega la solicitud liberando el horario.

### ⚠️ Incidencias
Módulo para reportar daños, mal funcionamiento o pérdidas de los recursos.
- **Operaciones:**
  - Un usuario puede registrar una incidencia seleccionando el espacio y/o material afectado, indicando su nivel de gravedad (baja, media, alta) y describiendo el problema.
  - El administrador recibe estos reportes para tomar acciones (ej. mandar un material a "mantenimiento").

### 🗑️ Papelera (Solo Administrador)
Aquí terminan los espacios o materiales que fueron eliminados. 
- **Operaciones:** En lugar de borrarse definitivamente, quedan en este archivo. El administrador puede presionar "Restaurar" para devolverlos a los catálogos principales.

---

## ⚙️ Perfil y Recuperación de Contraseña

### Mi Perfil
Todo usuario tiene acceso a la pantalla "Mi Perfil", donde puede personalizar su cuenta:
- **Datos Personales:** Modificar su nombre y ver su correo.
- **Avatar:** Subir o actualizar su foto de perfil.
- **Cambio de Contraseña:** Un formulario donde puede escribir su contraseña actual y actualizarla por una nueva. *Por seguridad, debe contener al menos 8 caracteres, 1 mayúscula y 1 número.*

### Recuperación de Contraseña ("Olvidé mi contraseña")
Si un usuario no puede iniciar sesión, cuenta con un flujo de recuperación totalmente integrado y seguro:
1. En la pantalla de inicio de sesión, el usuario presiona **"¿Olvidaste tu contraseña?"**
2. Se le pide que introduzca su **Correo Electrónico**.
3. El sistema valida si el correo existe:
   - **No existe:** Lanza una alerta visual informando que el correo no está en la base de datos.
   - **Sí existe:** El sistema genera internamente un **Token Encriptado** (un pase temporal) e inmediatamente redirige al usuario a la pantalla de "Restablecer Contraseña".
4. En la pantalla de restablecimiento (usando el token seguro), el usuario puede colocar una nueva contraseña sin necesidad de recordar la anterior.
5. Al guardar, el sistema invalida el token (para que no pueda ser usado dos veces) y la contraseña se actualiza exitosamente, permitiendo el inicio de sesión.
