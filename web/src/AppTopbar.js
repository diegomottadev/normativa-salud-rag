import React from 'react';
import { useNavigate } from 'react-router-dom';

const AppTopbar = (props) => {
    const navigate = useNavigate();

    return (
        <div className="layout-topbar">
            <button className="layout-topbar-logo p-link" onClick={() => navigate('/')}>
                <span className="marca">Normativa Salud</span>
            </button>

            <button className="layout-menu-button p-link" onClick={props.onMenuButtonClick} aria-label="Menú">
                <i className="pi pi-bars"></i>
            </button>
        </div>
    );
};

export default AppTopbar;
