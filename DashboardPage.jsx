import React, { useState, useEffect } from 'react';
import { Container, Row, Col, Card } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { studentService, attendanceService } from '../services/api';
import './DashboardPage.css';

const DashboardPage = () => {
  const [stats, setStats] = useState({
    totalStudents: 0,
    present: 0,
    absent: 0,
    percentage: 0,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const [studentsRes, summaryRes] = await Promise.all([
        studentService.getAll(),
        attendanceService.getSummary(),
      ]);

      const totalStudents = studentsRes.data.students.length;
      const summary = summaryRes.data.summary;

      setStats({
        totalStudents,
        present: summary.present,
        absent: summary.absent,
        percentage: summary.percentage,
      });
    } catch (error) {
      toast.error('Failed to load statistics');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="d-flex justify-content-center align-items-center" style={{ height: '80vh' }}>
        <div className="spinner-border" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    );
  }

  return (
    <Container fluid className="dashboard-page p-4">
      <div className="mb-5">
        <h1 className="mb-1">📊 Dashboard</h1>
        <p className="text-muted">Welcome to Attendance Management System</p>
      </div>

      <Row className="mb-4 g-3">
        <Col xs={12} sm={6} md={3}>
          <Card className="stat-card total-card">
            <Card.Body>
              <div className="d-flex justify-content-between align-items-start">
                <div>
                  <p className="stat-label">Total Students</p>
                  <h2 className="stat-value">{stats.totalStudents}</h2>
                </div>
                <span className="stat-icon">👥</span>
              </div>
            </Card.Body>
          </Card>
        </Col>

        <Col xs={12} sm={6} md={3}>
          <Card className="stat-card present-card">
            <Card.Body>
              <div className="d-flex justify-content-between align-items-start">
                <div>
                  <p className="stat-label">Present Today</p>
                  <h2 className="stat-value">{stats.present}</h2>
                </div>
                <span className="stat-icon">✅</span>
              </div>
            </Card.Body>
          </Card>
        </Col>

        <Col xs={12} sm={6} md={3}>
          <Card className="stat-card absent-card">
            <Card.Body>
              <div className="d-flex justify-content-between align-items-start">
                <div>
                  <p className="stat-label">Absent Today</p>
                  <h2 className="stat-value">{stats.absent}</h2>
                </div>
                <span className="stat-icon">❌</span>
              </div>
            </Card.Body>
          </Card>
        </Col>

        <Col xs={12} sm={6} md={3}>
          <Card className="stat-card percentage-card">
            <Card.Body>
              <div className="d-flex justify-content-between align-items-start">
                <div>
                  <p className="stat-label">Attendance %</p>
                  <h2 className="stat-value">{stats.percentage.toFixed(1)}%</h2>
                </div>
                <span className="stat-icon">📈</span>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row>
        <Col md={6}>
          <Card className="info-card">
            <Card.Body>
              <h5 className="mb-3">🚀 Quick Start</h5>
              <ul className="list-unstyled">
                <li className="mb-2">
                  <strong>1.</strong> Register students with face photos
                </li>
                <li className="mb-2">
                  <strong>2.</strong> Start attendance capture using camera
                </li>
                <li className="mb-2">
                  <strong>3.</strong> System recognizes faces automatically
                </li>
                <li>
                  <strong>4.</strong> Send SMS alerts to absent students
                </li>
              </ul>
            </Card.Body>
          </Card>
        </Col>

        <Col md={6}>
          <Card className="info-card">
            <Card.Body>
              <h5 className="mb-3">ℹ️ System Information</h5>
              <ul className="list-unstyled">
                <li className="mb-2">
                  <strong>Face Recognition:</strong> MediaPipe (Google)
                </li>
                <li className="mb-2">
                  <strong>Database:</strong> MongoDB
                </li>
                <li className="mb-2">
                  <strong>SMS Service:</strong> Fast2SMS
                </li>
                <li>
                  <strong>Backend:</strong> Flask REST API
                </li>
              </ul>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default DashboardPage;
