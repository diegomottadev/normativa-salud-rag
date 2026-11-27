// Servicio simulado: mismas formas que la API FastAPI (ver .claude/skills/ingeniero-rag/SKILL.md).
// Las normas existen, pero las citas son texto de prueba: no son el texto real de los artículos.

const AVISO_LEGAL = 'Esta respuesta muestra lo que dice la norma citada. No constituye asesoramiento legal.';
const URL_NORMATIVA = 'https://www.argentina.gob.ar/normativa';

const NORMAS = [
    {
        id: 'ley-26529',
        tipo: 'Ley',
        numero: '26.529',
        anio: 2009,
        organismo: 'Congreso de la Nación',
        titulo: 'Derechos del paciente en su relación con los profesionales e instituciones de la salud',
        url: URL_NORMATIVA,
        modificada_por: ['ley-26742'],
        derogada_por: null
    },
    {
        id: 'ley-26742',
        tipo: 'Ley',
        numero: '26.742',
        anio: 2012,
        organismo: 'Congreso de la Nación',
        titulo: 'Modificación de la Ley 26.529 (derechos del paciente)',
        url: URL_NORMATIVA,
        modificada_por: [],
        derogada_por: null
    },
    {
        id: 'ley-17132',
        tipo: 'Ley',
        numero: '17.132',
        anio: 1967,
        organismo: 'Poder Ejecutivo Nacional',
        titulo: 'Ejercicio de la medicina, odontología y actividades de colaboración',
        url: URL_NORMATIVA,
        modificada_por: [],
        derogada_por: null
    },
    {
        id: 'ley-26657',
        tipo: 'Ley',
        numero: '26.657',
        anio: 2010,
        organismo: 'Congreso de la Nación',
        titulo: 'Derecho a la protección de la salud mental',
        url: URL_NORMATIVA,
        modificada_por: [],
        derogada_por: null
    },
    {
        id: 'ley-25326',
        tipo: 'Ley',
        numero: '25.326',
        anio: 2000,
        organismo: 'Congreso de la Nación',
        titulo: 'Protección de los datos personales',
        url: URL_NORMATIVA,
        modificada_por: [],
        derogada_por: null
    }
];

const vigenciaDe = (id) => {
    const norma = NORMAS.find((n) => n.id === id);
    if (norma.derogada_por) return { estado: 'DEROGADA', modificada_por: norma.modificada_por, derogada_por: norma.derogada_por };
    if (norma.modificada_por.length) return { estado: 'MODIFICADA', modificada_por: norma.modificada_por, derogada_por: null };
    return { estado: 'VIGENTE', modificada_por: [], derogada_por: null };
};

const CASOS = [
    {
        claves: ['historia clínica', 'historia clinica'],
        respuesta: '[Respuesta de prueba] La Ley 26.529 regula la historia clínica en su capítulo IV. La norma fue modificada por la Ley 26.742: revisá el texto actualizado.',
        citas: [{ norma: 'Ley 26.529', norma_id: 'ley-26529', articulo: 'Art. 12', cita: '[Texto de prueba: acá va la cita textual verificada del artículo]' }]
    },
    {
        claves: ['consentimiento'],
        respuesta: '[Respuesta de prueba] El consentimiento informado está definido en la Ley 26.529, con el texto que le dio la Ley 26.742.',
        citas: [{ norma: 'Ley 26.529', norma_id: 'ley-26529', articulo: 'Art. 5', cita: '[Texto de prueba: acá va la cita textual verificada del artículo]' }]
    },
    {
        claves: ['salud mental', 'internación', 'internacion'],
        respuesta: '[Respuesta de prueba] La Ley 26.657 regula la internación en salud mental.',
        citas: [{ norma: 'Ley 26.657', norma_id: 'ley-26657', articulo: 'Art. 14', cita: '[Texto de prueba: acá va la cita textual verificada del artículo]' }]
    }
];

const esperar = (ms) => new Promise((r) => setTimeout(r, ms));

export async function preguntar(texto) {
    await esperar(700);
    const t = texto.toLowerCase();
    const caso = CASOS.find((c) => c.claves.some((k) => t.includes(k)));
    if (!caso) {
        return {
            estado: 'SIN_RESPUESTA',
            respuesta: 'No encontré en el corpus un artículo que responda la pregunta con una cita verificable.',
            citas: [],
            aviso_legal: AVISO_LEGAL
        };
    }
    return {
        estado: 'RESPONDIDA',
        respuesta: caso.respuesta,
        citas: caso.citas.map((c) => ({ ...c, url: URL_NORMATIVA, vigencia: vigenciaDe(c.norma_id) })),
        aviso_legal: AVISO_LEGAL
    };
}

export async function listarNormas() {
    await esperar(300);
    return NORMAS.map((n) => ({ ...n, vigencia: vigenciaDe(n.id) }));
}

export async function obtenerSalud() {
    await esperar(200);
    return {
        indice_cargado: true,
        version_corpus: 'simulado',
        normas: NORMAS.length,
        chunks: 0,
        modelos: [
            { nombre: 'qwen/qwen3.8-27b', con_cuota: true },
            { nombre: 'openai/gpt-oss-120b', con_cuota: true },
            { nombre: 'openai/gpt-oss-20b', con_cuota: true }
        ]
    };
}
