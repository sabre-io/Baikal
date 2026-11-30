<?php

namespace Baikal\Core\Mail;

use PHPMailer\PHPMailer\PHPMailer;

class SMTPMailer {
    protected $host;
    protected $port;
    protected $username;
    protected $password;

    function __construct($host, $port, $username, $password) {
        $this->host = $host;
        $this->port = (int) $port;
        $this->username = $username;
        $this->password = $password;
    }

    function send($to, $subject, $body, $fromName, $fromAddress, $replyToName, $replyToAddress) {
        $mail = new PHPMailer(true);
        $mail->isSMTP();
        $mail->Host = $this->host;
        $mail->Port = $this->port;
        if ($this->port === 465) {
            $mail->SMTPSecure = PHPMailer::ENCRYPTION_SMTPS;
        } elseif ($this->port === 587) {
            $mail->SMTPSecure = PHPMailer::ENCRYPTION_STARTTLS;
        }
        if ($this->username !== "") {
            $mail->SMTPAuth = true;
            $mail->Username = $this->username;
            $mail->Password = $this->password;
        }

        $mail->setFrom($fromAddress, $fromName);
        $mail->addReplyTo($replyToAddress, $replyToName);
        $mail->addAddress($to);
        $mail->addBCC($replyToAddress, $replyToName);
        $mail->isHTML(true);
        $mail->Subject = $subject;
        $mail->Body = $body;
        $mail->send();
    }
}
