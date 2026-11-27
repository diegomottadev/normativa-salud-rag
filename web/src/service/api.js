import axios from 'axios';
import * as simulado from './simulado';

// Si REACT_APP_API_URL está definida, se usa la API FastAPI; si no, el servicio simulado.
const API_URL = process.env.REACT_APP_API_URL;

export const usaDatosDePrueba = !API_URL;

const cliente = API_URL ? axios.create({ baseURL: API_URL, timeout: 60000 }) : null;

export async function preguntar(texto) {
    if (!cliente) return simulado.preguntar(texto);
    const { data } = await cliente.post('/preguntas', { pregunta: texto });
    return data;
}

export async function listarNormas() {
    if (!cliente) return simulado.listarNormas();
    const { data } = await cliente.get('/normas');
    return data;
}

export async function obtenerSalud() {
    if (!cliente) return simulado.obtenerSalud();
    const { data } = await cliente.get('/salud');
    return data;
}
