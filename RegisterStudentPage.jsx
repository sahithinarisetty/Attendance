import React, { useState, useRef, useEffect } from 'react';
import { Container, Form, Button, Card, Row, Col, Alert } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { studentService, faceService } from '../services/api';
import './RegisterStudentPage.css';

const RegisterStudentPage = () => {
  const [studentId, setStudentId] = useState('');
  const [name, setName] = useState('');
  const [rollNumber, setRollNumber] = useState('');
  const [branch, setBranch] = useState('');
  const [parentPhone, setParentPhone] = useState('');
  const [embedding, setEmbedding] = useState(null);
  const [loading, setLoading] = useState(false);
  const [capturing, setCapturing] = useState(false);
  const [students, setStudents] = useState([]);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    loadStudents();
  }, []);

  const loadStudents = async () => {
    try {
      const response = await studentService.getAll();
      setStudents(response.data.students);
    } catch (error) {
      toast.error('Failed to load students');
    }
  };

  const startCamera = async () => {
    try {
      setCapturing(true);
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch (error) {
      toast.error('Unable to access camera');
      setCapturing(false);
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setCapturing(false);
  };

  const captureFrame = async () => {
    if (!videoRef.current || !canvasRef.current) return;

    const context = canvasRef.current.getContext('2d');
    context.drawImage(videoRef.current, 0, 0, 640, 480);

    const imageData = canvasRef.current.toDataURL('image/jpeg');

    try {
      const response = await faceService.captureFrame(imageData);
      setEmbedding(response.data.embedding);
      toast.success('Face captured successfully!');
      stopCamera();
    } catch (error) {
      toast.error(error.response?.data?.error || 'Face capture failed');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!studentId || !name || !rollNumber || !branch || !parentPhone || !embedding) {
      toast.error('Please fill all fields and capture a face');
      return;
    }

    // Validate phone number format (10-12 digits)
    const phoneRegex = /^[0-9]{10,12}$/;
    if (!phoneRegex.test(parentPhone.replace(/[\s\-\+]/g, ''))) {
      toast.error('Phone number must be 10-12 digits');
      return;
    }

    setLoading(true);

    try {
      await studentService.register({
        student_id: studentId,
        name,
        roll_number: rollNumber,
        branch,
        parent_phone: parentPhone,
        embedding,
      });

      toast.success('Student registered successfully!');
      setStudentId('');
      setName('');
      setRollNumber('');
      setBranch('');
      setParentPhone('');
      setEmbedding(null);
      loadStudents();
    } catch (error) {
      toast.error(error.response?.data?.error || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container fluid className="register-page p-4">
      <h1 className="mb-4">👤 Register Student</h1>

      <Row className="g-4">
        <Col lg={6}>
          <Card className="capture-card">
            <Card.Header className="bg-primary text-white">
              Face Capture
            </Card.Header>
            <Card.Body>
              {!capturing && !embedding && (
                <Button variant="primary" className="w-100 mb-3" onClick={startCamera}>
                  📷 Start Camera
                </Button>
              )}

              {capturing && (
                <>
                  <div className="video-container mb-3">
                    <video
                      ref={videoRef}
                      autoPlay
                      playsInline
                      width="100%"
                      height="360"
                      style={{ borderRadius: '8px' }}
                    />
                  </div>
                  <div className="d-grid gap-2">
                    <Button variant="success" onClick={captureFrame}>
                      ✅ Capture Face
                    </Button>
                    <Button variant="secondary" onClick={stopCamera}>
                      ❌ Cancel
                    </Button>
                  </div>
                </>
              )}

              {embedding && (
                <Alert variant="success">
                  ✅ Face captured successfully! Face data saved.
                  <hr />
                  <Button variant="primary" size="sm" onClick={startCamera}>
                    📷 Capture Again
                  </Button>
                </Alert>
              )}

              <canvas ref={canvasRef} width="640" height="480" style={{ display: 'none' }} />
            </Card.Body>
          </Card>
        </Col>

        <Col lg={6}>
          <Card className="form-card">
            <Card.Header className="bg-primary text-white">
              Student Information
            </Card.Header>
            <Card.Body>
              <Form onSubmit={handleSubmit}>
                <Form.Group className="mb-3">
                  <Form.Label>Student ID</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="e.g., 101"
                    value={studentId}
                    onChange={(e) => setStudentId(e.target.value)}
                    required
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Name</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="e.g., Rahul"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Roll Number</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="e.g., A001"
                    value={rollNumber}
                    onChange={(e) => setRollNumber(e.target.value)}
                    required
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Branch</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="e.g., CSE"
                    value={branch}
                    onChange={(e) => setBranch(e.target.value)}
                    required
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Parent Phone Number</Form.Label>
                  <Form.Control
                    type="tel"
                    placeholder="e.g., 9876543210"
                    value={parentPhone}
                    onChange={(e) => setParentPhone(e.target.value)}
                    required
                  />
                </Form.Group>

                <Form.Group className="mb-4">
                  <Form.Label>Face Embedding</Form.Label>
                  <div className="p-2 bg-light rounded">
                    {embedding ? (
                      <span className="text-success">✅ Face captured</span>
                    ) : (
                      <span className="text-muted">❌ No face captured</span>
                    )}
                  </div>
                </Form.Group>

                <Button
                  variant="success"
                  type="submit"
                  disabled={loading || !embedding}
                  className="w-100"
                >
                  {loading ? 'Registering...' : '✅ Register Student'}
                </Button>
              </Form>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {students.length > 0 && (
        <Row className="mt-5">
          <Col>
            <Card>
              <Card.Header className="bg-info text-white">
                📋 Registered Students ({students.length})
              </Card.Header>
              <Card.Body className="p-0">
                <div className="table-responsive">
                  <table className="table table-hover mb-0">
                    <thead className="table-light">
                      <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Roll Number</th>
                        <th>Branch</th>
                        <th>Parent Phone</th>
                      </tr>
                    </thead>
                    <tbody>
                      {students.map((student) => (
                        <tr key={student.student_id}>
                          <td>{student.student_id}</td>
                          <td>{student.name}</td>
                          <td>{student.roll_number}</td>
                          <td>{student.branch}</td>
                          <td>{student.parent_phone}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}
    </Container>
  );
};

export default RegisterStudentPage;
