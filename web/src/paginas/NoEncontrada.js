import React from 'react';
import { Link } from 'react-router-dom';

const NoEncontrada = () => (
    <div className="card">
        <h5>Página no encontrada</h5>
        <p>
            <Link to="/">Volver a la consulta</Link>
        </p>
    </div>
);

export default NoEncontrada;
