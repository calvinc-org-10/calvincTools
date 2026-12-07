from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QLabel, QLineEdit, QCheckBox, QDialogButtonBox, QVBoxLayout, QMessageBox,
)

from calvincTools.database import get_cMenu_sessionmaker, Repository
from calvincTools.utils.forms import cQFmFldWidg

from .pwegg import change_password, verify_password
from calvincTools.usr_auth.decorators import active_user_required


@active_user_required
class chngPW_dlg(QDialog):

    def __init__(self, parent = None):   # parent:QWidget = None
        super().__init__(parent)
        
        from .models import User
        self._ORMmodel = User

        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setWindowTitle(self.tr('Change Password'))

        self.dlgButtons = None # self.dlgButtons:QDialogButtonBoxto be defined later, but must exist now

        lblDlgTitle = QLabel(self.tr('Change Password'))

        self.pw_old = cQFmFldWidg(widgType=QLineEdit, lblText=self.tr('Old Password'), parent=self)
        self.pw_old.signalFldChanged.connect(self.enableOKButton)   # enable OK button only when all PW info is given and valid
        # self.pw_old.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw_new = cQFmFldWidg(widgType=QLineEdit, lblText=self.tr('New Password'), parent=self)
        self.pw_new.signalFldChanged.connect(self.check_pwnew_confirm)   # check if new PW and confirm match whenever new PW is changed
        # self.pw_new.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw_new_confirm = cQFmFldWidg(widgType=QLineEdit, lblText=self.tr('Confirm New Password'), parent=self)
        self.pw_new_confirm.signalFldChanged.connect(self.check_pwnew_confirm)   # check if new PW and confirm match whenever confirm PW is changed
        # self.pw_new_confirm.setEchoMode(QLineEdit.EchoMode.Password)

        from . import current_user
        cUsr = current_user()
        assert cUsr is not None and cUsr.is_authenticated, "User must be logged in to access this view."
        if cUsr.is_superuser: # or cUsr.has_permission('usr_auth.change_password_optional'):
            self.pw_optional = cQFmFldWidg(widgType=QCheckBox, lblText=self.tr('Password Optional'), lblChkBxYesNo={True: "PW OPT", False: ""}, parent=self)
            self.pw_optional.signalFldChanged.connect(self.pwoptional_changed)   # enable OK button only when all PW info is given and valid
        else:
            self.pw_optional = None
        # add pw_optional to layout if a superuser
        
        self.dlgButtons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel,
            Qt.Orientation.Horizontal,
            )
        self.dlgButtons.accepted.connect(self.accept)
        self.dlgButtons.rejected.connect(self.reject)
        self.dlgButtons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)

        layoutMine = QVBoxLayout()
        layoutMine.addWidget(lblDlgTitle)
        layoutMine.addWidget(self.pw_old)
        layoutMine.addWidget(self.pw_new)
        layoutMine.addWidget(self.pw_new_confirm)
        if self.pw_optional:
            layoutMine.addWidget(self.pw_optional)
        layoutMine.addWidget(self.dlgButtons)

        self.setLayout(layoutMine)
    # __init__
    
    ##########################################
    ########    execute this dialog

    def exec_chg_PW(self, userID:int, require_oldPW:bool = True) -> None:
        self.required_oldPW = require_oldPW
        if not require_oldPW:
            self.pw_old.setVisible(False)
        ret = super().exec()
        if ret == QDialog.DialogCode.Accepted:
            self.usrRec = Repository(get_cMenu_sessionmaker(),self._ORMmodel).get_by_id(userID)
            assert self.usrRec, f"User with ID {userID} not found."
            
            oldPW_entrd = self.pw_old.text() if require_oldPW else None
            if require_oldPW and not self.usrRec.check_password(oldPW_entrd):
                QMessageBox.critical(self, self.tr('Error'), self.tr('Old password is required.'))
                return None

            newPW = self.pw_new.text()
            newPW_confirm = self.pw_new_confirm.text()
            writeChanges = False
            PWmatch = self.is_newpw_eq_confirm()
            if PWmatch is False:
                QMessageBox.critical(self, self.tr('Error'), self.tr('New password and confirmation do not match.'))
                return None
            elif PWmatch is True:
                # change PW logic should be implemented here
                self.usrRec.set_password(newPW)
                writeChanges = True
            # if PWmatch check
            
            PWopt = self.pw_optional.Value() if self.pw_optional else self.usrRec.password_optional     # type: ignore
            if self.pw_optional and PWopt != self.usrRec.password_optional:
                self.usrRec.password_optional = PWopt           # type: ignore
                writeChanges = True
            
            if writeChanges:
                Repository(get_cMenu_sessionmaker(), self._ORMmodel).update(self.usrRec)
        else:
            return None
    # exec_CM_MItm

    def is_newpw_eq_confirm(self) -> bool | None:
        newPW = self.pw_new.text()
        newPW_confirm = self.pw_new_confirm.text()
        if newPW == '' or newPW_confirm == '':
            return None     # not ready to compare if both not given yet
        return newPW == newPW_confirm
    
    def enableOKButton(self):
        if not self.dlgButtons:
            return
        oldPW = self.pw_old.text()
        newPW = self.pw_new.text()
        newPW_confirm = self.pw_new_confirm.text()
        PWopt = self.pw_optional.Value() if self.pw_optional else self.usrRec.password_optional     # type: ignore

        all_pwInfo_given = False
        if self.required_oldPW and not self.pw_old.text():
            all_pwInfo_given = False
        else:
            if self.pw_optional:
                if self.pw_new.text() != '' or self.pw_new_confirm.text() != '':
                    all_pwInfo_given = self.is_newpw_eq_confirm() or False
                else:
                    all_pwInfo_given = True
                # endif new passwords given and match
            else:
                all_pwInfo_given = self.is_newpw_eq_confirm() or False
            # endif pw_optional check
        # end of all_pwInfo_given logic
        
        self.dlgButtons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(all_pwInfo_given)
    # enableOKButton

    def check_pwnew_confirm(self):
        if self.is_newpw_eq_confirm() == False:
            QMessageBox.warning(self, self.tr('Warning'), self.tr('New password and confirmation do not match.'))
        self.enableOKButton()
    # check_pwnew_confirm
    
    def pwoptional_changed(self):
        self.enableOKButton()
    # pwoptional_changed
# chngPW_dlg
    def end_of_class(self):
        """ place this after the all methods and comments in the class, to avoid accidentally leaving out a method or comment when copying/pasting or refactoring code"""
        pass
    
    