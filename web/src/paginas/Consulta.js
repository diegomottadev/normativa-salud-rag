import React, { useState } from 'react';
import { InputTextarea } from 'primereact/inputtextarea';
import { Button } from 'primereact/button';
import { Tag } from 'primereact/tag';
import { Message } from 'primereact/message';
import { Chip } from 'primereact/chip';
import { preguntar } from '../service/api';
import { VigenciaTag, textoVigencia } from '../componentes/Vigencia';

const EJEMPLOS = ['¿Quién puede acceder a la historia clínica?', '¿Qué es el consentimiento informado?', '¿Cuándo procede una internación involuntaria en salud mental?'];

const Cita = ({ cita }) => {
    const aviso = textoVigencia(cita.vigencia);
    return (
        <div className="cita mb-3">
            <div className="flex align-items-center gap-2 mb-2 flex-wrap">
                <strong>
                    {cita.norma} · {cita.articulo}
                </strong>
                <VigenciaTag vigencia={cita.vigencia} />
                {cita.url && (
                    <a href={cita.url} target="_blank" rel="noopener noreferrer" className="ml-auto">
                        Ver norma <i className="pi pi-external-link text-sm" />
                    </a>
                )}
            </div>
            <blockquote className="cita-textual">{cita.cita}</blockquote>
            {aviso && <Message severity={cita.vigencia.estado === 'DEROGADA' ? 'error' : 'warn'} text={aviso} className="w-full justify-content-start mt-2" />}
        </div>
    );
};

const Resultado = ({ pregunta, resultado }) => (
    <div className="card">
        <div className="flex align-items-center gap-2 mb-3">
            <h5 className="m-0">{pregunta}</h5>
            {resultado.estado === 'RESPONDIDA' ? <Tag severity="success" value="Respondida" className="ml-auto" /> : <Tag severity="warning" value="Sin respuesta" className="ml-auto" />}
        </div>
        <p className="line-height-3">{resultado.respuesta}</p>
        {resultado.citas.length > 0 && (
            <>
                <h6>Citas</h6>
                {resultado.citas.map((c, i) => (
                    <Cita key={i} cita={c} />
                ))}
            </>
        )}
        <small className="text-color-secondary">
            <i className="pi pi-info-circle mr-1" />
            {resultado.aviso_legal}
        </small>
    </div>
);

const Consulta = () => {
    const [texto, setTexto] = useState('');
    const [cargando, setCargando] = useState(false);
    const [error, setError] = useState(null);
    const [historial, setHistorial] = useState([]);

    const enviar = async (pregunta) => {
        const q = (pregunta ?? texto).trim();
        if (!q || cargando) return;
        setCargando(true);
        setError(null);
        try {
            const resultado = await preguntar(q);
            setHistorial((h) => [{ pregunta: q, resultado }, ...h]);
            setTexto('');
        } catch (e) {
            setError('No se pudo consultar la API. Revisá que esté levantada y que REACT_APP_API_URL sea correcta.');
        } finally {
            setCargando(false);
        }
    };

    const onKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            enviar();
        }
    };

    return (
        <div className="grid">
            <div className="col-12">
                <div className="card">
                    <h5>Consultá la normativa sanitaria nacional</h5>
                    <p className="text-color-secondary">Cada respuesta trae la cita textual del artículo y avisa si la norma fue modificada o derogada. Si no hay una cita verificable, el sistema no responde.</p>
                    <InputTextarea value={texto} onChange={(e) => setTexto(e.target.value)} onKeyDown={onKeyDown} rows={3} autoResize className="w-full" placeholder="Escribí tu pregunta…" disabled={cargando} />
                    <div className="flex align-items-center gap-2 mt-3 flex-wrap">
                        {EJEMPLOS.map((ej) => (
                            <Chip key={ej} label={ej} className="cursor-pointer" onClick={() => enviar(ej)} />
                        ))}
                        <Button label="Preguntar" icon="pi pi-send" loading={cargando} onClick={() => enviar()} disabled={!texto.trim()} className="ml-auto" />
                    </div>
                    {error && <Message severity="error" text={error} className="w-full justify-content-start mt-3" />}
                </div>
            </div>
            <div className="col-12">
                {historial.map((h, i) => (
                    <Resultado key={historial.length - i} {...h} />
                ))}
            </div>
        </div>
    );
};

export default Consulta;
