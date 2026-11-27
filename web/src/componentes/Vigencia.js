import React from 'react';
import { Tag } from 'primereact/tag';

const SEVERIDAD = { VIGENTE: 'success', MODIFICADA: 'warning', DEROGADA: 'danger' };
const ETIQUETA = { VIGENTE: 'Vigente', MODIFICADA: 'Modificada', DEROGADA: 'Derogada' };

export const VigenciaTag = ({ vigencia }) => <Tag severity={SEVERIDAD[vigencia.estado]} value={ETIQUETA[vigencia.estado]} />;

export const textoVigencia = (vigencia) => {
    if (vigencia.estado === 'DEROGADA') return `Derogada por ${vigencia.derogada_por}. No la uses como norma vigente.`;
    if (vigencia.estado === 'MODIFICADA') return `Modificada por ${vigencia.modificada_por.join(', ')}. Revisá el texto actualizado.`;
    return null;
};
