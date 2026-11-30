<?php

namespace Baikal\Core\Mail;

class CustomIMipPlugin extends \Sabre\CalDAV\Schedule\IMipPlugin {
    protected $mailer;

    function __construct(\Baikal\Core\Mail\SMTPMailer $mailer, $sEmail = null) {
        parent::__construct($sEmail);
        $this->mailer = $mailer;
    }

    protected function mail($to, $subject, $body, array $headers) {
        $fromAddress = $this->senderEmail;
        $fromName = "";
        $replyToAddress = $this->senderEmail;
        $replyToName = "";

        if (isset($headers["From"])) {
            preg_match("/<([^>]+)>/", $headers["From"], $matches);
            if (!empty($matches[1])) {
                $fromAddress = $matches[1];
            }
        }
        if (isset($headers["Reply-To"])) {
            preg_match("/<([^>]+)>/", $headers["Reply-To"], $matches);
            if (!empty($matches[1])) {
                $replyToAddress = $matches[1];
            }
        }

        $this->mailer->send($to, $subject, $body, $fromName, $fromAddress, $replyToName, $replyToAddress);
    }
}
