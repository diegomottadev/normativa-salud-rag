import React, { useEffect, useState } from 'react';
import { Tag } from 'primereact/tag';
import { Message } from 'primereact/message';
import { ProgressSpinner } from 'primereact/progressspinner';
import { obtenerSalud, usaDatosDePrueba } from '../service/api';

const Dato = ({ etiqueta, valor }) => (
    <div className="col-12 md:col-3">
        <div className="card text-center">
            <div className="text-color-secondary mb-2">{etiqueta}</div>
            <div className="text-2xl font-bold">{valor}</div>
        </div>
    </div>
);

const Estado = () => {
    const [salud, setSalud] = useState(null);
    const [error, setError] = useState(null);

    useEffect(() => {
        obtenerSalud()
            .then(setSalud)
            .catch(() => setError('La API no responde.'));
    }, []);

    if (error) return <Message severity="error" text={error} className="w-full justify-content-start" />;
    if (!salud) return <ProgressSpinner />;

    return (
        <div className="grid">
            <Dato etiqueta="Fuente" valor={usaDatosDePrueba ? 'Datos de prueba' : 'API'} />
            <Dato etiqueta="Índice" valor={salud.indice_cargado ? <Tag severity="success" value="Cargado" /> : <Tag severity="danger" value="No cargado" />} />
            <Dato etiqueta="Versión del corpus" valor={salud.version_corpus} />
            <Dato etiqueta="Normas" valor={salud.normas} />
            <div className="col-12">
                <div className="card">
                    <h5>Modelos de Groq</h5>
                    <ul className="list-none p-0 m-0">
                        {salud.modelos.map((m) => (
                            <li key={m.nombre} className="flex align-items-center justify-content-between py-2 border-bottom-1 surface-border">
                                <code>{m.nombre}</code>
                                {m.con_cuota ? <Tag severity="success" value="Con cuota" /> : <Tag severity="danger" value="Sin cuota" />}
                            </li>
                        ))}
                    </ul>
                </div>
            </div>
        </div>
    );
};

export default Estado;
