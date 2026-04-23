import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Navbar, Nav, Offcanvas } from 'react-bootstrap';
import './Sidebar.css';

const Sidebar = ({ username, onLogout }) => {
  const navigate = useNavigate();
  const [show, setShow] = useState(false);

  const handleLogout = () => {
    onLogout();
    navigate('/login');
  };

  const handleNavClick = () => {
    setShow(false);
  };

  return (
    <>
      <Navbar bg="dark" expand="lg" sticky="top" className="mb-0">
        <div className="container-fluid">
          <Navbar.Brand as={Link} to="/dashboard" className="text-white fw-bold">
            📸 Attendance System
          </Navbar.Brand>
          <Navbar.Toggle aria-controls="offcanvasNavbar" onClick={() => setShow(true)} />
          <Navbar.Offcanvas
            id="offcanvasNavbar"
            aria-labelledby="offcanvasNavbarLabel"
            placement="start"
            show={show}
            onHide={() => setShow(false)}
          >
            <Offcanvas.Header closeButton>
              <Offcanvas.Title id="offcanvasNavbarLabel">Menu</Offcanvas.Title>
            </Offcanvas.Header>
            <Offcanvas.Body>
              <Nav className="flex-column flex-lg-row ms-auto w-100 gap-2">
                <Nav.Link as={Link} to="/dashboard" onClick={handleNavClick}>
                  📊 Dashboard
                </Nav.Link>
                <Nav.Link as={Link} to="/register-student" onClick={handleNavClick}>
                  👤 Register Student
                </Nav.Link>
                <Nav.Link as={Link} to="/attendance" onClick={handleNavClick}>
                  ✅ Take Attendance
                </Nav.Link>
                <Nav.Link as={Link} to="/records" onClick={handleNavClick}>
                  📋 Records
                </Nav.Link>
                <Nav.Link as={Link} to="/sms-alerts" onClick={handleNavClick}>
                  📱 SMS Alerts
                </Nav.Link>
                <hr className="d-lg-none" />
                <div className="d-flex flex-column gap-2 w-100">
                  <span className="text-muted small">👤 {username}</span>
                  <button
                    className="btn btn-danger btn-sm w-100"
                    onClick={() => {
                      handleLogout();
                      handleNavClick();
                    }}
                  >
                    🚪 Logout
                  </button>
                </div>
              </Nav>
            </Offcanvas.Body>
          </Navbar.Offcanvas>
        </div>
      </Navbar>
    </>
  );
};

export default Sidebar;
import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import './Sidebar.css';

const Sidebar = () => {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('access_token');
    navigate('/login');
  };

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <h4>🎓 Attendance</h4>
        <p className="text-muted small">Face Recognition System</p>
      </div>

      <nav className="nav-menu">
        <Link to="/dashboard" className="nav-item">
          <i className="bi bi-speedometer2"></i> Dashboard
        </Link>
        <Link to="/register-student" className="nav-item">
          <i className="bi bi-person-plus"></i> Register Student
        </Link>
        <Link to="/attendance" className="nav-item">
          <i className="bi bi-camera"></i> Take Attendance
        </Link>
        <Link to="/records" className="nav-item">
          <i className="bi bi-table"></i> Attendance Records
        </Link>
        <Link to="/sms-alerts" className="nav-item">
          <i className="bi bi-chat-dots"></i> SMS Alerts
        </Link>
      </nav>

      <div className="sidebar-footer">
        <button className="btn btn-outline-danger btn-sm w-100" onClick={handleLogout}>
          🚪 Logout
        </button>
      </div>
    </div>
  );
};

export default Sidebar;
