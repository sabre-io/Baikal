<?php

#################################################################
#  Copyright notice
#
#  (c) 2013 Jérôme Schneider <mail@jeromeschneider.fr>
#  All rights reserved
#
#  http://formal.codr.fr
#
#  This script is part of the Formal project. The Formal
#  project is free software; you can redistribute it
#  and/or modify it under the terms of the GNU General Public
#  License as published by the Free Software Foundation; either
#  version 2 of the License, or (at your option) any later version.
#
#  The GNU General Public License can be found at
#  http://www.gnu.org/copyleft/gpl.html.
#
#  This script is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  This copyright notice MUST APPEAR in all copies of the script!
#################################################################

namespace Formal\Core;

class Message {
    private function __construct() {
    }

    static function error($sMessage, $sTitle = "") {
        if ($sTitle !== "") {
            $sTitle = '<h3 class="alert-heading">' . $sTitle . '</h3>';
        }

        $sHtml = <<<HTML
<div id="message" class="alert alert-danger">
	{$sTitle}
	{$sMessage}
</div>
HTML;

        return $sHtml;
    }

    static function notice($sMessage, $sTitle = "", $bClose = true) {
        $sClose = "";
        $sDismissible = "";

        if ($sTitle !== "") {
            $sTitle = '<h3 class="alert-heading">' . $sTitle . '</h3>';
        }

        if ($bClose === true) {
            $sClose = '<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>';
            $sDismissible = " alert-dismissible";
        }

        $sHtml = <<<HTML
<div id="message" class="alert alert-info{$sDismissible}">
	{$sClose}
	{$sTitle}
	{$sMessage}
</div>
HTML;

        return $sHtml;
    }

    static function warningConfirmMessage($sHeader, $sDescription, $sActionUrl, $sActionLabel, $sCancelUrl, $sCancelLabel = "Cancel") {
        $sCsrfToken = htmlspecialchars($_SESSION['CSRF_TOKEN']);

        $sHtml = <<<HTML
<div id="message" class="alert alert-danger">
	<h3 class="alert-heading">{$sHeader}</h3>
	{$sDescription}
	<form action="{$sActionUrl}" method="post">
		<input type="hidden" name="CSRF_TOKEN" value="{$sCsrfToken}" />
		<input type="hidden" name="confirm" value="1" />
		<button type="submit" class="btn btn-danger">{$sActionLabel}</button> <a class="btn btn-light" href="{$sCancelUrl}">Cancel</a>
	</form>
</div>
HTML;

        return $sHtml;
    }
}
