import React, { useState, useEffect } from 'react';
import { Container, Form, Button, Card, Table, Badge, Alert } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { absenteeService } from '../services/api';
import './SMSAlertsPage.css';

const SMSAlertsPage = () => {
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [absentees, setAbsentees] = useState([]);
  const [selectedAbsentees, setSelectedAbsentees] = useState(new Set());
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState('Attendance Alert: You were absent today.');

  useEffect(() => {
    loadAbsentees();
  }, [selectedDate]);

  const loadAbsentees = async () => {
    setLoading(true);
    try {
      const response = await absenteeService.getAbsentees(selectedDate);
      console.log('Absentees Response:', response.data);
      
      setAbsentees(response.data.absentees || []);
      setSelectedAbsentees(new Set());
      
      if (!response.data.absentees || response.data.absentees.length === 0) {
        console.warn('No absentees found for date:', selectedDate);
      }
    } catch (error) {
      console.error('Error loading absentees:', error.response?.data || error.message);
      toast.error('Failed to load absentees: ' + (error.response?.data?.error || error.message));
    } finally {
      setLoading(false);
    }
  };

  const toggleAbsentee = (studentId) => {
    const newSelected = new Set(selectedAbsentees);
    if (newSelected.has(studentId)) {
      newSelected.delete(studentId);
    } else {
      newSelected.add(studentId);
    }
    setSelectedAbsentees(newSelected);
  };

  const selectAll = () => {
    if (selectedAbsentees.size === absentees.length) {
      setSelectedAbsentees(new Set());
    } else {
      setSelectedAbsentees(new Set(absentees.map((a) => a.student_id)));
    }
  };

  const sendSMS = async () => {
    if (selectedAbsentees.size === 0) {
      toast.error('Please select at least one student');
      return;
    }

    if (!message.trim()) {
      toast.error('Please enter a message');
      return;
    }

    setSending(true);
    try {
      const response = await absenteeService.sendSMS(
        Array.from(selectedAbsentees),
        message
      );

      toast.success(`✅ SMS sent to ${response.data.sent} student(s)`);

      if (response.data.failed.length > 0) {
        toast.error(`❌ Failed to send to ${response.data.failed.length} student(s)`);
      }

      setSelectedAbsentees(new Set());
      loadAbsentees();
    } catch (error) {
      if (error.response?.data?.error?.includes('not configured')) {
        toast.error('❌ SMS service not configured. Please set Fast2SMS API key in backend .env');
      } else {
        toast.error(error.response?.data?.error || 'Failed to send SMS');
      }
    } finally {
      setSending(false);
    }
  };

  return (
    <Container fluid className="sms-alerts-page p-4">
      <h1 className="mb-4">📱 SMS Alerts</h1>

      <Alert variant="info">
        <strong>ℹ️ SMS Service:</strong> Uses Fast2SMS API. Configure your API key in the backend
        .env file to enable SMS functionality.
      </Alert>

      <Card className="mb-4 filter-card">
        <Card.Body>
          <div className="d-flex gap-3 align-items-end flex-wrap">
            <div>
              <Form.Label>Select Date</Form.Label>
              <Form.Control
                type="date"
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
              />
            </div>
            <Button variant="primary" onClick={loadAbsentees} disabled={loading}>
              🔄 Load Absentees
            </Button>
          </div>
        </Card.Body>
      </Card>

      <Card className="mb-4 message-card">
        <Card.Header className="bg-warning text-dark">
          SMS Message Template
        </Card.Header>
        <Card.Body>
          <Form.Group>
            <Form.Label>Message</Form.Label>
            <Form.Control
              as="textarea"
              rows={3}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="Enter SMS message"
            />
            <Form.Text className="text-muted">
              Characters: {message.length} (Max: 160)
            </Form.Text>
          </Form.Group>
        </Card.Body>
      </Card>

      <Card className="absentees-card">
        <Card.Header className="bg-danger text-white d-flex justify-content-between align-items-center">
          <span>Absent Students ({absentees.length})</span>
          <Button
            variant="light"
            size="sm"
            onClick={selectAll}
            disabled={absentees.length === 0}
          >
            {selectedAbsentees.size === absentees.length ? 'Deselect All' : 'Select All'}
          </Button>
        </Card.Header>
        <Card.Body className="p-0">
          {loading ? (
            <div className="text-center p-4">
              <div className="spinner-border" role="status">
                <span className="visually-hidden">Loading...</span>
              </div>
            </div>
          ) : absentees.length === 0 ? (
            <p className="p-4 text-muted mb-0">No absent students for this date</p>
          ) : (
            <div className="table-responsive">
              <Table hover className="mb-0">
                <thead className="table-light">
                  <tr>
                    <th style={{ width: '50px' }}>
                      <Form.Check
                        type="checkbox"
                        checked={selectedAbsentees.size === absentees.length}
                        onChange={selectAll}
                      />
                    </th>
                    <th>Student ID</th>
                    <th>Name</th>
                    <th>Parent Phone</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {absentees.map((student) => (
                    <tr
                      key={student.student_id}
                      className={selectedAbsentees.has(student.student_id) ? 'table-active' : ''}
                    >
                      <td>
                        <Form.Check
                          type="checkbox"
                          checked={selectedAbsentees.has(student.student_id)}
                          onChange={() => toggleAbsentee(student.student_id)}
                        />
                      </td>
                      <td>{student.student_id}</td>
                      <td>{student.name}</td>
                      <td>{student.parent_phone || 'N/A'}</td>
                      <td>
                        <Badge bg="danger">❌ Absent</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </div>
          )}
        </Card.Body>
        <Card.Footer className="bg-light">
          <div className="d-flex gap-2 justify-content-between">
            <span className="text-muted">Selected: {selectedAbsentees.size} students</span>
            <Button
              variant="success"
              onClick={sendSMS}
              disabled={selectedAbsentees.size === 0 || sending}
            >
              {sending ? '📤 Sending SMS...' : '📤 Send SMS'}
            </Button>
          </div>
        </Card.Footer>
      </Card>
    </Container>
  );
};

export default SMSAlertsPage;
