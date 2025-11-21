## Objetivo Principal

Analizar meticulosamente el frame de Figma adjunto (landing page completo de veterinaria) y convertirlo a una aplicación Angular 20 con precisión **pixel-perfect**, aplicando las mejores prácticas de desarrollo Angular moderno.

## Instrucciones de Análisis del Frame

### 1. Análisis Exhaustivo del Frame de Figma

Usar el MCP server **"figma-desktop"** para:

- **Obtener contexto del diseño completo**: Usar `get_design_context` para extraer toda la información del frame
- **Capturar screenshot**: Usar `get_screenshot` para referencia visual exacta
- **Extraer metadatos**: Usar `get_metadata` para estructura del diseño
- **Obtener variables de diseño**: Usar `get_variable_defs` para tokens de color, espaciado, tipografía

### 2. Análisis Pixel-Perfect Requerido

Analizar y documentar con precisión absoluta:

#### **Layout y Estructura**

- Dimensiones exactas de cada sección (header, hero, servicios, precios, equipo, footer)
- Espaciado interno (padding) y externo (margin) de cada elemento
- Sistema de grid y breakpoints responsivos
- Posicionamiento absoluto/relativo de elementos superpuestos

#### **Tipografía**

- Familias de fuentes exactas utilizadas
- Tamaños de fuente en px/rem para cada elemento de texto
- Peso de fuente (font-weight) específico
- Altura de línea (line-height) exacta
- Espaciado entre letras (letter-spacing)
- Alineación de texto

#### **Colores**

- Paleta de colores completa con valores hexadecimales exactos
- Gradientes (si aplica) con paradas de color precisas
- Colores de hover/estados interactivos
- Transparencias (opacity/alpha) específicas

#### **Imágenes y Gráficos**

- Dimensiones exactas de cada imagen
- Bordes redondeados (border-radius) específicos
- Sombras (box-shadow) con valores exactos de desplazamiento, blur, spread
- Máscaras o recortes aplicados
- Ratios de aspecto

**IMPORTANTE - Imágenes Disponibles:**

- Todas las imágenes del frame de Figma ya están disponibles en la carpeta `public/images/`
- Para referenciarlas en HTML usar la ruta relativa: `images/nombre-imagen.jpg`
- Ejemplo de uso: `<img src="images/cat-551554_640.jpg" alt="descripción" />`
- No es necesario descargar o procesar imágenes adicionales

**IMPORTANTE - Iconos SVG Disponibles:**

- Los iconos SVG del diseño están disponibles en la carpeta `public/svg/`
- Referenciar en HTML con ruta relativa: `svg/nombre-icon.svg`
- Verificar dimensiones y usos en el diseño de Figma

#### **Botones y Elementos Interactivos**

- Dimensiones exactas (width, height)
- Padding interno específico
- Border-radius para esquinas redondeadas
- Sombras y efectos hover
- Estados (normal, hover, active, disabled)

#### **Secciones Específicas del Landing**

**Header/Navegación**:

- Logo con icono SVG de patita y texto "Vetcare"
- Menú de navegación central con items: "Home", "Our Service", "About Us"
- Botón CTA "Contact Us" con borde redondeado

**Hero Section**:

- Badge destacado con fondo naranja semi-transparente y borde naranja
- Título principal grande
- Descripción
- Dos botones de acción: "Book Appointment" (naranja) y "Get Started" (outlined)
- Grid de 4 imágenes cuadradas con **border-radius diferenciados** (cada imagen tiene su propio estilo de esquinas redondeadas - no usar border-radius uniforme)
- Ornamentos decorativos SVG posicionados de forma absoluta, algunos con rotaciones

**Features Strip**:

- Barra horizontal naranja con ítems repetidos
- Cada ítem incluye un icono de certificado SVG y texto
- Diseño tipo marquee/scroll horizontal

**Sección de Servicios**: Cards con iconos, descripciones y layout en grid
**Testimonios**: Tarjetas con avatares, testimonios y ratings
**Precios**: Planes de precios en cards, algunos destacados
**Equipo**: Grid de fotos del equipo con información
**Footer**: Links organizados en columnas, información de contacto, redes sociales

### 3. Implementación en Angular 20

#### **Mejores Prácticas Angular 20**

- **Componentes Standalone**: Convertir todo a standalone components
- **Control Flow Moderno**: Usar `@if`, `@for`, `@switch` en lugar de directivas estructurales
- **Signals**: Implementar estado reactivo con signals donde sea apropiado
- **OnPush Change Detection**: Optimizar rendimiento
- **Typed Reactive Forms**: Para formularios de contacto/citas

#### **Estructura de Componentes y Rutas Exactas**

El proyecto Angular está ubicado en: `demo-mcp-figma-angular/`

**IMPORTANTE**: Debes generar código para MÚLTIPLES componentes, cada uno en su propia carpeta:

```
demo-mcp-figma-angular/src/app/
├── app.ts                          ← Componente principal que integra todos
├── app.html                        ← Template que usa todos los componentes
├── app.scss                        ← Estilos del app
├── components/
│   ├── header/
│   │   ├── header.ts              ← @Component({ selector: 'app-header', ... })
│   │   ├── header.html            ← Template del header
│   │   └── header.scss            ← Estilos del header
│   ├── hero/
│   │   ├── hero.ts                ← @Component({ selector: 'app-hero', ... })
│   │   ├── hero.html              ← Template del hero
│   │   └── hero.scss              ← Estilos del hero
│   ├── services/
│   │   ├── services.ts            ← @Component({ selector: 'app-services', ... })
│   │   ├── services.html
│   │   └── services.scss
│   ├── testimonials/
│   │   ├── testimonials.ts        ← @Component({ selector: 'app-testimonials', ... })
│   │   ├── testimonials.html
│   │   └── testimonials.scss
│   ├── pricing/
│   │   ├── pricing.ts             ← @Component({ selector: 'app-pricing', ... })
│   │   ├── pricing.html
│   │   └── pricing.scss
│   ├── team/
│   │   ├── team.ts                ← @Component({ selector: 'app-team', ... })
│   │   ├── team.html
│   │   └── team.scss
│   └── footer/
│       ├── footer.ts              ← @Component({ selector: 'app-footer', ... })
│       ├── footer.html
│       └── footer.scss
└── styles.scss                     ← Estilos globales, variables, design tokens

public/
├── images/                         ← Todas las imágenes del frame (ya disponibles)
└── svg/                           ← Todos los iconos SVG (ya disponibles)
```

**Nota sobre Imágenes y SVGs:**

- Las imágenes del frame están en `public/images/`. Usar: `src="images/archivo.jpg"`
- Los iconos SVG están en `public/svg/`. Usar: `src="svg/icono.svg"`

#### **Requerimientos Técnicos**

- **CSS Responsivo**: Mobile-first approach con breakpoints exactos
- **Accessibility**: ARIA labels, keyboard navigation, semantic HTML
- **Performance**: Lazy loading de imágenes, optimización de bundle
- **TypeScript**: Tipado estricto para todos los componentes
- **SCSS**: Variables para colores, espaciado, fuentes extraídas del diseño. Usar metodología BEM para nomenclatura de clases.
- **🚫 PROHIBIDO USAR TAILWIND CSS**: Debes generar TODO el CSS/SCSS manualmente. No uses clases de Tailwind ni ningún framework CSS externo.

### 4. Puntos Clave para Precisión Pixel-Perfect

#### **Atención Especial a:**

- **Border-Radius Diferenciados**: Las imágenes del hero NO tienen border-radius uniforme. Cada una tiene su propio estilo de esquinas redondeadas según el diseño de Figma.

- **Badge del Hero**: Tiene un fondo naranja semi-transparente con borde naranja sólido. Extraer valores exactos de transparencia del diseño.

- **Iconos SVG**: Usar los archivos de `public/svg/` con las dimensiones que indica Figma. Algunos pueden estar rotados o escalados.

- **Ornamentos Decorativos**: El diseño incluye elementos SVG posicionados de forma absoluta con rotaciones. No omitirlos.

- **Features Strip**: Barra naranja horizontal que recorre toda la página. Usar los iconos de certificado de la carpeta SVG.

- **Centrado Vertical del Hero**: El contenido del hero está centrado verticalmente en su sección. Verificar el método de centrado en Figma.

- **Tipografía**: Importar y usar "Inter Tight" con los pesos correctos que indica el diseño.

### 5. Formato de Output Requerido

**CRÍTICO**: Debes generar tu respuesta en el siguiente formato estructurado para que el sistema pueda procesar automáticamente cada componente:

````markdown
## COMPONENT: header

### HTML (header.html)

```html
<nav class="header">
	<!-- Código del header aquí -->
</nav>
```
````

### TypeScript (header.ts)

```typescript
import { Component } from '@angular/core';

@Component({
	selector: 'app-header',
	standalone: true,
	imports: [],
	templateUrl: './header.html',
	styleUrl: './header.scss',
})
export class HeaderComponent {
	// Código TypeScript aquí
}
```

### SCSS (header.scss)

```scss
.header {
	// Estilos del header aquí
}
```

## COMPONENT: hero

### HTML (hero.html)

```html
<!-- Hero section HTML -->
```

### TypeScript (hero.ts)

```typescript
// Hero component TypeScript
```

### SCSS (hero.scss)

```scss
// Hero component styles
```

## COMPONENT: services

### HTML (services.html)

```html
<!-- Services section HTML -->
```

### TypeScript (services.ts)

```typescript
// Services component TypeScript
```

### SCSS (services.scss)

```scss
// Services component styles
```

## COMPONENT: testimonials

### HTML (testimonials.html)

```html
<!-- Testimonials section HTML -->
```

### TypeScript (testimonials.ts)

```typescript
// Testimonials component TypeScript
```

### SCSS (testimonials.scss)

```scss
// Testimonials component styles
```

## COMPONENT: pricing

### HTML (pricing.html)

```html
<!-- Pricing section HTML -->
```

### TypeScript (pricing.ts)

```typescript
// Pricing component TypeScript
```

### SCSS (pricing.scss)

```scss
// Pricing component styles
```

## COMPONENT: team

### HTML (team.html)

```html
<!-- Team section HTML -->
```

### TypeScript (team.ts)

```typescript
// Team component TypeScript
```

### SCSS (team.scss)

```scss
// Team component styles
```

## COMPONENT: footer

### HTML (footer.html)

```html
<!-- Footer section HTML -->
```

### TypeScript (footer.ts)

```typescript
// Footer component TypeScript
```

### SCSS (footer.scss)

```scss
// Footer component styles
```

## MAIN APP COMPONENT

### HTML (app.html)

```html
<app-header></app-header>
<app-hero></app-hero>
<app-services></app-services>
<app-testimonials></app-testimonials>
<app-pricing></app-pricing>
<app-team></app-team>
<app-footer></app-footer>
```

### TypeScript (app.ts)

```typescript
import { Component } from '@angular/core';
import { HeaderComponent } from './components/header/header';
import { HeroComponent } from './components/hero/hero';
import { ServicesComponent } from './components/services/services';
import { TestimonialsComponent } from './components/testimonials/testimonials';
import { PricingComponent } from './components/pricing/pricing';
import { TeamComponent } from './components/team/team';
import { FooterComponent } from './components/footer/footer';

@Component({
	selector: 'app-root',
	standalone: true,
	imports: [
		HeaderComponent,
		HeroComponent,
		ServicesComponent,
		TestimonialsComponent,
		PricingComponent,
		TeamComponent,
		FooterComponent,
	],
	templateUrl: './app.html',
	styleUrl: './app.scss',
})
export class App {
	title = 'vetcare-landing-page';
}
```

## SHARED STYLES (styles.scss)

```scss
// Variables de diseño (colores, tipografía, espaciados)
:root {
	--primary-color: #ff6b35; // Color naranja principal del diseño
	--secondary-color: #...;
	// ... más variables
}

// Reset y estilos globales
* {
	margin: 0;
	padding: 0;
	box-sizing: border-box;
}

body {
	font-family: 'Inter Tight', sans-serif;
	// ... más estilos globales
}
```

**Este formato es OBLIGATORIO** porque el sistema automatizado parseará tu respuesta extrayendo cada sección y creará los archivos correspondientes en las rutas correctas.

### 6. Proceso de Implementación

1. Analizar exhaustivamente el frame de Figma con todas las herramientas MCP disponibles
2. Identificar las 7 secciones principales: header, hero, services, testimonials, pricing, team, footer
3. Extraer design tokens (colores, tipografía, espaciados) para `styles.scss`
4. Para CADA componente, generar código completo y funcional en el formato especificado arriba
5. Asegurar que cada componente:
   - Sea standalone
   - Use las rutas correctas para assets (`images/...`, `svg/...`)
   - Implemente el diseño pixel-perfect
   - Use selectores correctos (`app-header`, `app-hero`, etc.)
   - Tenga imports correctos en TypeScript
6. Generar el componente principal `app` que integra todos los componentes
7. Generar `styles.scss` con variables globales y tokens de diseño

### 7. Validación de Precisión

**Verificar que:**

- El logo usa el SVG de patita con el estilo correcto
- El badge del hero tiene el fondo semi-transparente naranja con borde
- Cada imagen del hero tiene su border-radius específico (no uniforme)
- Los iconos SVG están integrados desde `public/svg/` con las dimensiones correctas
- La barra de características (features strip) está implementada con el fondo naranja
- Los ornamentos decorativos están posicionados y rotados correctamente
- La tipografía usa "Inter Tight" con los pesos del diseño
- Los colores coinciden exactamente con la paleta de Figma
- El espaciado entre elementos es consistente con el diseño

**Comparar visualmente** el resultado con el screenshot de Figma y medir dimensiones con DevTools para verificar precisión.

## Resultado Esperado

Una aplicación Angular 20 que replique el diseño de Figma con **precisión absoluta**, aplicando las mejores prácticas modernas de Angular y asegurando una experiencia de usuario idéntica al diseño original.

---

## Mapeo Automático de Componentes a Archivos

**El sistema procesará tu respuesta automáticamente de la siguiente manera:**

1. **Extracción por Componente**: El parser buscará cada sección `## COMPONENT: [nombre]` en tu respuesta
2. **Creación de Carpetas**: Para cada componente, se creará automáticamente la carpeta `demo-mcp-figma-angular/src/app/components/[nombre]/`
3. **Escritura de Archivos**: Los bloques de código HTML, TypeScript y SCSS se guardarán como:
   - `[nombre].html`
   - `[nombre].ts`
   - `[nombre].scss`
4. **Componente Principal**: La sección `## MAIN APP COMPONENT` actualizará los archivos en `demo-mcp-figma-angular/src/app/`
5. **Estilos Globales**: La sección `## SHARED STYLES` se guardará en `demo-mcp-figma-angular/src/styles.scss`

**Por lo tanto, tu respuesta debe seguir EXACTAMENTE el formato especificado en la sección 5.**

## Errores Comunes a Evitar

**Errores de Formato (Críticos - Rompen el Parser):**

- No omitir los encabezados `## COMPONENT: [nombre]`
- No cambiar el formato de las secciones `### HTML (archivo.html)`
- No olvidar los bloques de código con triple backtick y el tipo (`html, `typescript, ```scss)
- No generar un solo componente monolítico - DEBES generar los 7 componentes + app + shared

**Errores de Implementación:**

- No usar placeholders para el logo - integrar el SVG real de `public/svg/`
- No aplicar el mismo border-radius a todas las imágenes del hero - cada una es diferente
- No omitir la barra de características naranja (features strip)
- No olvidar los ornamentos decorativos con rotaciones
- No usar tipografía por defecto - importar "Inter Tight"
- No ignorar la semi-transparencia del badge del hero
- **🚫 NO USAR TAILWIND CSS** - Generar SCSS completo y personalizado

**Errores de Rutas:**

- No usar rutas absolutas - usar rutas relativas desde `public/` (ej: `images/foto.jpg`, no `/public/images/foto.jpg`)
- No inventar nombres de archivos - usar los archivos reales que existen en `public/images/` y `public/svg/`

```

```
