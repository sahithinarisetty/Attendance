import React, { useState, useRef, useEffect } from 'react';
import { Container, Button, Card, Row, Col, ListGroup, Badge } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { faceService, attendanceService } from '../services/api';
import './AttendancePage.css';

const AttendancePage = () => {
  const [isRunning, setIsRunning] = useState(false);
  const [recognizedStudents, setRecognizedStudents] = useState(new Set());
  const [attendanceList, setAttendanceList] = useState([]);
  const [processedImage, setProcessedImage] = useState(null);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const frameIntervalRef = useRef(null);

  const startAttendance = async () => {
    try {
      setIsRunning(true);
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }

      toast.success('Attendance capture started');
      captureAndRecognize();
    } catch (error) {
      toast.error('Unable to access camera');
      setIsRunning(false);
    }
  };

  const stopAttendance = async () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    if (frameIntervalRef.current) {
      clearInterval(frameIntervalRef.current);
      frameIntervalRef.current = null;
    }

    setIsRunning(false);

    // Mark absentees
    if (recognizedStudents.size > 0) {
      try {
        await attendanceService.markAbsentees();
        toast.success('Absentees marked');
      } catch (error) {
        console.error('Error marking absentees:', error);
      }
    }
  };

  const captureAndRecognize = () => {
    frameIntervalRef.current = setInterval(async () => {
      if (!videoRef.current || !canvasRef.current) return;

      try {
        const context = canvasRef.current.getContext('2d');
        context.drawImage(videoRef.current, 0, 0, 640, 480);
        const imageData = canvasRef.current.toDataURL('image/jpeg');

        const response = await faceService.recognizeFaces(imageData);

        setProcessedImage(response.data.processed_image);

        // Mark recognized students as present
        if (response.data.recognized && response.data.recognized.length > 0) {
          for (const student of response.data.recognized) {
            if (!recognizedStudents.has(student.student_id)) {
              await attendanceService.mark(student.student_id, 'Present');
              setRecognizedStudents((prev) => new Set([...prev, student.student_id]));

              // Add to list
              setAttendanceList((prev) => [
                ...prev,
                {
                  student_id: student.student_id,
                  name: student.name,
                  similarity: student.similarity,
                  timestamp: new Date().toLocaleTimeString(),
                },
              ]);

              toast.success(`✅ ${student.name} marked present`);
            }
          }
        }
      } catch (error) {
        console.error('Recognition error:', error);
      }
    }, 1000); // Capture every 1 second
  };

  const resetAttendance = () => {
    setRecognizedStudents(new Set());
    setAttendanceList([]);
    setProcessedImage(null);
    toast.info('Attendance reset');
  };

  return (
    <Container fluid className="attendance-page p-4">
      <h1 className="mb-4">✅ Take Attendance</h1>

      <Row className="g-4">
        <Col lg={8}>
          <Card className="camera-card">
            <Card.Header className="bg-primary text-white">
              Live Camera Feed
            </Card.Header>
            <Card.Body className="p-0">
              {!isRunning ? (
                <div className="no-video">
                  <p className="text-muted">📷 Camera not active</p>
                </div>
              ) : (
                <>
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    width="100%"
                    height="480"
                  />
                  {processedImage && (
                    <img
                      src={processedImage}
                      alt="Processed"
                      width="100%"
                      height="480"
                      style={{ display: isRunning ? 'block' : 'none' }}
                    />
                  )}
                </>
              )}
            </Card.Body>
            <Card.Footer className="bg-light">
              <div className="d-grid gap-2 d-md-flex justify-content-md-center">
                {!isRunning ? (
                  <Button variant="success" size="lg" onClick={startAttendance}>
                    🎥 Start Attendance
                  </Button>
                ) : (
                  <>
                    <Button variant="danger" size="lg" onClick={stopAttendance}>
                      ⏹️ Stop Attendance
                    </Button>
                    <Button variant="warning" size="lg" onClick={resetAttendance}>
                      🔄 Reset
                    </Button>
                  </>
                )}
              </div>
            </Card.Footer>
          </Card>
        </Col>

        <Col lg={4}>
          <Card className="recognition-card h-100">
            <Card.Header className="bg-success text-white">
              Recognized Students ({recognizedStudents.size})
            </Card.Header>
            <Card.Body className="p-0" style={{ maxHeight: '500px', overflowY: 'auto' }}>
              {attendanceList.length === 0 ? (
                <p className="text-muted p-3 mb-0">No students recognized yet</p>
              ) : (
                <ListGroup variant="flush">
                  {attendanceList.map((item, index) => (
                    <ListGroup.Item key={index} className="py-3">
                      <div className="d-flex justify-content-between align-items-start">
                        <div>
                          <h6 className="mb-1">
                            {item.student_id} - {item.name}
                          </h6>
                          <small className="text-muted">
                            {item.timestamp}
                          </small>
                          <br />
                          <Badge bg="info" className="mt-1">
                            {(item.similarity * 100).toFixed(1)}% match
                          </Badge>
                        </div>
                        <span className="fs-5">✅</span>
                      </div>
                    </ListGroup.Item>
                  ))}
                </ListGroup>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <canvas ref={canvasRef} width="640" height="480" style={{ display: 'none' }} />
    </Container>
  );
};

export default AttendancePage;
