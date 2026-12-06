<?php
declare(strict_types=1);
function respond(int $status, string $message): never {
    http_response_code($status);
    echo json_encode(['ok' => false, 'error' => $message]);
    exit;
}
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') respond(405, 'POST required.');
if ((int)($_SERVER['CONTENT_LENGTH'] ?? 0) > 1024) respond(413, 'Request is too large.');
require_once __DIR__ . '/functions.php';
initialize_variables();
if (!$useLogin) respond(403, 'Enable Allsky WebUI login to use browser calibration.');
useLogin();
if (!is_logged_in()) respond(403, 'Sign in to the Allsky WebUI before calibrating.');
if (!CSRFValidate()) respond(403, 'Reload the Allsky WebUI and try again.');
if (session_status() !== PHP_SESSION_ACTIVE || session_id() === '') respond(503, 'Could not open a calibration session.');
$key = hash('sha256', session_id());
session_write_close();
$action = $_POST['action'] ?? '';
$frame = $_POST['frame'] ?? '';
$ticket = $_POST['ticket'] ?? '';
$confirm = $_POST['confirmed'] ?? '';
if (!is_string($action) || !in_array($action, ['list','preview','solve','apply','history','restore'], true)
    || !is_string($frame) || strlen($frame)>64
    || !is_string($ticket) || strlen($ticket)>48 || !is_string($confirm) || strlen($confirm)>3) {
    respond(400, 'Invalid calibration request.');
}
$home = dirname(__DIR__, 2);
$runner = $home . '/.rotator-calibration-code/rotator-calibrate.py';
if (!defined('ALLSKY_IMAGES') || !is_file($runner)) respond(503, 'Calibration helper is not installed.');
set_time_limit(55);
$command = ['/usr/bin/timeout','--kill-after=2s','48s','/usr/bin/nice','-n','10','/usr/bin/python3',
    $runner,$home,(string)ALLSKY_IMAGES,$key,$action,$frame,$ticket,$confirm];
$spec = [0 => ['file','/dev/null','r'],1=>['pipe','w'],2=>['file','/dev/null','w']];
$process = proc_open($command, $spec, $pipes);
if (!is_resource($process)) respond(503, 'Could not start the calibration helper.');
$data = stream_get_contents($pipes[1], 6000000);
fclose($pipes[1]);
$status = proc_close($process);
if ($status !== 0 || !is_string($data) || !is_array(json_decode($data,true))) respond(503,'Calibration helper failed or timed out.');
echo $data;
