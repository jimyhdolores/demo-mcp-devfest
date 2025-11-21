## Objetivo Principal

Convertir el frame de Figma (landing page de veterinaria) a una aplicación Angular 20 con **precisión pixel-perfect**. El código generado debe ser **visualmente idéntico** al diseño original de Figma.

## 1. Extracción de Datos de Figma

El sistema ya proporciona automáticamente:

- **Metadatos**: Estructura, jerarquía, posiciones y dimensiones (`get_metadata`)
- **Variables de diseño**: Colores, tipografías, espaciados (`get_variable_defs`)
- **Contexto completo**: Información detallada del diseño (`get_design_context`)
- **Screenshot**: Referencia visual del diseño original

## 2. Fidelidad Visual Crítica

### **🎯 REGLA ABSOLUTA: Replicar EXACTAMENTE el diseño de Figma**

Cada elemento debe coincidir con el diseño original en:

#### **Formas y Recortes de Imágenes**

- **CRÍTICO**: Las imágenes tienen formas específicas (círculos, rectángulos redondeados, formas orgánicas)
- Extraer el **border-radius EXACTO** de cada imagen del metadata de Figma
- Cada imagen puede tener valores diferentes de border-radius en cada esquina:
  - Ejemplo: `border-radius: 50% 20% 30% 40%` (esquinas irregulares)
  - Ejemplo: `border-radius: 50%` (círculo perfecto)
  - Ejemplo: `border-radius: 32px` (esquinas redondeadas uniformes)
- **NO asumir** que todas las imágenes usan el mismo border-radius
- **NO aplicar** border-radius genérico sin verificar en Figma
- Si Figma muestra máscaras o clip-paths, replicarlos con CSS `clip-path`

#### **Dimensiones y Proporciones**

- Ancho y alto exactos de cada elemento según metadata de Figma
- Respetar aspect-ratio de imágenes (usar CSS `aspect-ratio` o padding-bottom trick)
- Mantener proporciones del grid layout

#### **Espaciado**

- Padding y margin exactos entre elementos
- Gap en grid/flexbox según diseño
- Espaciado vertical entre secciones

#### **Tipografía**

- Font-family exacta (Inter Tight con pesos específicos)
- Font-size, line-height, letter-spacing precisos
- Font-weight específico para cada texto

#### **Colores**

- Usar valores hexadecimales exactos de las variables de Figma
- Respetar opacidades (rgba) cuando aplique
- Gradientes con stops de color precisos

### **Assets Disponibles**

**Imágenes** (en `public/images/`):

- Usar ruta relativa: `src="images/archivo.jpg"`
- Consultar la guía de mapeo de assets proporcionada para usar la imagen correcta
- NO inventar nombres de archivos

**Iconos SVG** (en `public/svg/`):

- Usar ruta relativa: `src="svg/icono.svg"`
- Respetar dimensiones y rotaciones del diseño

## 3. Componentes del Landing Page

Generar 7 componentes standalone de Angular:

1. **header**: Navegación con logo, menú, botón CTA
2. **hero**: Sección principal con título, imágenes en grid (con formas específicas), ornamentos
3. **services**: Grid de tarjetas de servicios con iconos
4. **testimonials**: Tarjetas de testimonios con avatares y ratings
5. **pricing**: Planes de precios con tarjeta destacada
6. **team**: Grid de fotos del equipo profesional
7. **footer**: Links, contacto, redes sociales

## 4. Implementación Angular 20

### **Stack Técnico**

- Standalone components
- Control flow moderno: `@if`, `@for`, `@switch`
- Signals para estado reactivo
- TypeScript estricto
- SCSS con variables CSS
- **🚫 NO usar Tailwind** ni frameworks CSS

### **Estructura de Archivos**

```
demo-mcp-figma-angular/src/app/
├── components/
│   ├── header/    → header.ts, header.html, header.scss
│   ├── hero/      → hero.ts, hero.html, hero.scss
│   ├── services/  → services.ts, services.html, services.scss
│   ├── testimonials/ → testimonials.ts, testimonials.html, testimonials.scss
│   ├── pricing/   → pricing.ts, pricing.html, pricing.scss
│   ├── team/      → team.ts, team.html, team.scss
│   └── footer/    → footer.ts, footer.html, footer.scss
├── app.ts, app.html, app.scss (componente principal)
└── styles.scss (variables globales, reset)
```

## 5. Extracción de Formas de Imágenes (PASO CRÍTICO)

### **Proceso Obligatorio para CADA Imagen**

1. **Localizar la imagen en el metadata XML de Figma**:

   ```xml
   <layer type="IMAGE" name="foto-veterinario" id="123:456"
          x="100" y="200" width="300" height="300"
          cornerRadius="150" />
   <!-- cornerRadius="150" con width="300" = 150/300 = 50% = círculo -->
   ```

2. **Calcular el border-radius en CSS**:

   - Si `cornerRadius` = `width/2` → usar `border-radius: 50%` (círculo perfecto)
   - Si `cornerRadius` < `width/2` → usar `border-radius: [valor]px`
   - Si múltiples valores → buscar `topLeftRadius`, `topRightRadius`, etc.

3. **Casos especiales**:
   - **Círculos**: `border-radius: 50%; aspect-ratio: 1;`
   - **Óvalos**: `border-radius: 50%; aspect-ratio: [w/h];`
   - **Esquinas asimétricas**: `border-radius: 40% 60% 55% 45% / 50% 50% 50% 50%;`

### **Ejemplo Real del Metadata**

```xml
<!-- Hero - 4 imágenes con DIFERENTES formas -->
<layer type="IMAGE" name="pomerania-dog" cornerRadius="200" width="200" height="200"/>
<!-- border-radius: 50% (círculo) -->

<layer type="IMAGE" name="cat-white" cornerRadius="32" width="220" height="180"/>
<!-- border-radius: 32px (rectángulo redondeado) -->

<layer type="IMAGE" name="cavalier-king" cornerRadius="150" width="200" height="200"/>
<!-- border-radius: 50% (círculo) -->

<layer type="IMAGE" name="beagle-puppy" cornerRadius="24" width="210" height="200"/>
<!-- border-radius: 24px (rectángulo con esquinas suaves) -->
```

### **Implementación en SCSS**

```scss
.hero__images {
	display: grid;
	grid-template-columns: repeat(2, 1fr);
	gap: 16px; // Extraer del metadata
}

.hero__image {
	width: 100%;
	object-fit: cover;
	overflow: hidden;

	&--circle {
		border-radius: 50%;
		aspect-ratio: 1;
	}

	&--rounded-32 {
		border-radius: 32px;
	}

	&--rounded-24 {
		border-radius: 24px;
	}
}
```

## 6. Checklist de Verificación

Antes de generar código, confirmar en el metadata de Figma:

- [ ] Border-radius de CADA imagen (hero, team, testimonials)
- [ ] Dimensiones y aspect-ratio de imágenes
- [ ] Gap entre elementos del grid
- [ ] Padding/margin de secciones
- [ ] Box-shadow de cards
- [ ] Transform: rotate() de ornamentos
- [ ] Opacity de badge del hero
- [ ] Font-weights específicos
- [ ] Colores hexadecimales exactos

## 7. Formato de Output OBLIGATORIO

El sistema parseará automáticamente tu respuesta. **Usar EXACTAMENTE este formato**:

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

## 8. Instrucciones Críticas de Implementación

### **🔴 PRIORIDAD ABSOLUTA: Formas de Imágenes**

**Problema común**: Las imágenes se renderizan como rectángulos cuando deben ser círculos u otras formas.

**Solución obligatoria**:

1. Inspeccionar el metadata de Figma para CADA imagen
2. Identificar si usa `border-radius` o `clip-path`
3. Aplicar los valores EXACTOS en el SCSS:

```scss
// Ejemplo: Imagen con círculo perfecto
.hero__image--circle {
	border-radius: 50%;
	overflow: hidden;
}

// Ejemplo: Imagen con esquinas asimétricas
.hero__image--organic {
	border-radius: 45% 55% 60% 40% / 50% 45% 55% 50%;
	overflow: hidden;
}

// Ejemplo: Imagen con rectángulo redondeado
.hero__image--rounded {
	border-radius: 32px;
	overflow: hidden;
}
```

### **🔴 VERIFICACIÓN DE ASSETS**

Usar ÚNICAMENTE los archivos listados en la guía de mapeo de assets proporcionada.
**NO inventar nombres** de archivos.

### **🔴 Responsive y Layout**

- Usar CSS Grid/Flexbox según el diseño de Figma
- Extraer valores de gap, padding, margin del metadata
- Mantener proporciones con `aspect-ratio`

## 9. Errores Críticos a Evitar

### **❌ Errores que Rompen la Fidelidad Visual**

1. **Formas de imágenes incorrectas**

   - ❌ Aplicar `border-radius: 16px` a todas las imágenes
   - ✅ Extraer border-radius ESPECÍFICO de cada imagen del metadata

2. **Assets inexistentes**

   - ❌ `<img src="images/veterinario-1.jpg">` (inventado)
   - ✅ Consultar guía de mapeo y usar archivos reales

3. **Layout inconsistente**

   - ❌ Usar valores aproximados de espaciado
   - ✅ Extraer padding/margin exactos del metadata

4. **Tipografía genérica**

   - ❌ `font-family: Arial, sans-serif`
   - ✅ `font-family: 'Inter Tight', sans-serif` con @import

5. **Colores incorrectos**
   - ❌ `background: orange`
   - ✅ Usar variables de Figma: `background: #FF8935`

### **❌ Errores de Formato (Rompen el Parser)**

- NO omitir encabezados `## COMPONENT: [nombre]`
- NO cambiar formato de secciones `### HTML (archivo.html)`
- NO olvidar bloques de código `html, `typescript, ```scss
- NO generar componente monolítico - generar 7 componentes + app + shared

### **🚫 Prohibiciones Absolutas**

- NO usar Tailwind CSS ni frameworks CSS
- NO inventar nombres de archivos
- NO usar rutas absolutas (`/public/...`)
- NO aplicar estilos uniformes sin verificar diseño
