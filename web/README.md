# Frontend

Interfaz web de normativa-salud-rag, hecha sobre el template **Babylon React 9.0.0** de PrimeTek
(PrimeReact 9, PrimeFlex 3, React 18, react-router 6, react-scripts 5).

## Páginas

- **Consulta** (`/`): pregunta en lenguaje natural y muestra la respuesta, las citas textuales, la vigencia de cada norma y el aviso legal. Si no hay una cita verificable, muestra "Sin respuesta".
- **Normas** (`/normas`): el corpus, con su vigencia y quién modifica o deroga cada norma.
- **Estado** (`/estado`): índice cargado, versión del corpus y cuota de los modelos de Groq.

## Correr

```bash
npm install
npm start                                       # datos de prueba (src/service/simulado.js)
REACT_APP_API_URL=http://localhost:8000 npm start   # contra la API FastAPI
```

Sin `REACT_APP_API_URL`, la app usa un servicio simulado con las mismas formas que la API
(`POST /preguntas`, `GET /normas`, `GET /salud`). Las normas simuladas existen, pero sus citas son texto de prueba.
