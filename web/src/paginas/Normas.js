import React, { useEffect, useState } from 'react';
import { DataTable } from 'primereact/datatable';
import { Column } from 'primereact/column';
import { InputText } from 'primereact/inputtext';
import { Message } from 'primereact/message';
import { listarNormas } from '../service/api';
import { VigenciaTag } from '../componentes/Vigencia';

const Normas = () => {
    const [normas, setNormas] = useState([]);
    const [cargando, setCargando] = useState(true);
    const [filtro, setFiltro] = useState('');
    const [error, setError] = useState(null);

    useEffect(() => {
        listarNormas()
            .then(setNormas)
            .catch(() => setError('No se pudo cargar el corpus desde la API.'))
            .finally(() => setCargando(false));
    }, []);

    const encabezado = (
        <div className="flex align-items-center justify-content-between flex-wrap gap-2">
            <h5 className="m-0">Normas del corpus</h5>
            <span className="p-input-icon-left">
                <i className="pi pi-search" />
                <InputText value={filtro} onChange={(e) => setFiltro(e.target.value)} placeholder="Buscar" />
            </span>
        </div>
    );

    const relaciones = (n) => {
        const partes = [];
        if (n.modificada_por.length) partes.push(`Modificada por: ${n.modificada_por.join(', ')}`);
        if (n.derogada_por) partes.push(`Derogada por: ${n.derogada_por}`);
        return partes.join(' · ') || '—';
    };

    return (
        <div className="grid">
            <div className="col-12">
                <div className="card">
                    {error && <Message severity="error" text={error} className="w-full justify-content-start mb-3" />}
                    <DataTable value={normas} loading={cargando} header={encabezado} globalFilter={filtro} dataKey="id" sortField="anio" sortOrder={-1} responsiveLayout="scroll" emptyMessage="No hay normas.">
                        <Column field="tipo" header="Tipo" sortable />
                        <Column field="numero" header="Número" sortable />
                        <Column field="anio" header="Año" sortable />
                        <Column field="titulo" header="Título" />
                        <Column field="organismo" header="Organismo" sortable />
                        <Column header="Vigencia" body={(n) => <VigenciaTag vigencia={n.vigencia} />} />
                        <Column header="Relaciones" body={relaciones} />
                        <Column
                            header=""
                            body={(n) =>
                                n.url && (
                                    <a href={n.url} target="_blank" rel="noopener noreferrer" aria-label="Ver norma">
                                        <i className="pi pi-external-link" />
                                    </a>
                                )
                            }
                        />
                    </DataTable>
                </div>
            </div>
        </div>
    );
};

export default Normas;
