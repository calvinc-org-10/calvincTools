from typing import (
    Any, List, Type, Text, 
)

from PySide6.QtCore import (Qt, QObject, Signal, )
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QWidget, 
    QLabel, QLineEdit, QTextEdit,
    QPushButton, QCheckBox,
    )

from sqlalchemy.orm import Session, sessionmaker

from calvincTools.database import (get_cMenu_sessionmaker, Repository, )
from calvincTools.utils.forms import (cSRFSingleRecordForm, cQFormFieldDef)
from calvincTools.utils.forms.definitions.cQFormLayout import cQFormLayout

from .models import User
from .pwegg import verify_password


class LoginForm(cSRFSingleRecordForm):
    """
    Form for login page.
    """
    # _formname = 'Login Form'
    _ORMmodel = User
    _ssnmaker = get_cMenu_sessionmaker()
    
    login_successful = Signal()
    
    
    def __init__(self, 
        formname: str|None = None,
        logo: QPixmap|None = None,
        retries: int = 3,
        field_defs: List[cQFormFieldDef] | None = None,
        model: Type[Any]|None = None,
        ssnmaker: sessionmaker[Session] | None = None,
        parent: QWidget | None = None,
        *args, **kwds: Any
        ) -> None:
        
        self._logo = logo or QPixmap()
        self._retries = retries
        self._numtries = 0
        
        super().__init__(
            formname=formname,
            field_defs=field_defs,
            model=model,
            ssnmaker=ssnmaker,
            parent=parent,
            *args, **kwds
            )
        self.setcurrRec(None)
    
        
    def _buildFormLayout(self) -> cQFormLayout:
        layouts = super()._buildFormLayout()
        
        # add elements to the layout
        if not self._logo.isNull():
            pixmap = self._logo
            logo_label = QLabel()
            logo_label.setPixmap(pixmap)
            logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layouts.main.insertWidget(0, logo_label, alignment=Qt.AlignmentFlag.AlignCenter)
            
        return layouts
    
    def defineFields(self):
        from calvincTools import calvincTools
        dev_mode = getattr(calvincTools().app_config, 'DEV_MODE', False)
        loginBtn_row = 8 if dev_mode else 6

        flds = [
            cQFormFieldDef(
                name='versioninfo',
                field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                label=' ',
                label_alignment=Qt.AlignmentFlag.AlignCenter,
                position=(0, 0, 1, 3),
                widget_type=QLabel,
            ),
            cQFormFieldDef(
                name='loginmsg',
                field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                label=' ',
                label_alignment=Qt.AlignmentFlag.AlignLeft,
                position=(1, 0, 1, 3),
                widget_type=QLabel,
            ),
            cQFormFieldDef(
                name='username', 
                label='Username', 
                widget_type=QLineEdit,
                position=(2,0)
                ),
            cQFormFieldDef(
                name='password', 
                label='Password', 
                widget_type=QLineEdit,
                position=(3,0),
                ),
            cQFormFieldDef(
                name='login', 
                field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                label='Login', 
                position=(loginBtn_row,0),
                widget_type=QPushButton,
                on_change=self._on_login_clicked
            ),
            cQFormFieldDef(
                name='greeting',
                field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                label=' ',
                position=(loginBtn_row + 1,0),
                widget_type=QLabel,
            ),
            cQFormFieldDef(
                name='appnews',
                field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                label=' ',
                position=(1, 2, loginBtn_row + 2, 1),
                widget_type=QTextEdit,
                readonly=True,
            ),
            ###################################
            # showPW toggle
            cQFormFieldDef(
                name='showPW',
                field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                label='Show Password',  # this will be blanked out later, so only the icon shows
                position=(3, 1),
                widget_type=QPushButton,
                on_change=self._on_show_pw_toggled
            ),
        ]
        
        if dev_mode:
            flds.extend([
                # devLogin toggle (for development purposes, if needed)
                cQFormFieldDef(
                    name='devLogin',
                    field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                    label='Dev Login', 
                    position=(4, 0),
                    widget_type=QPushButton,
                    on_change=self._on_dev_login_clicked
                ),
                # show dflt PW label (for development purposes, if needed)
                cQFormFieldDef(
                    name='dfltPW',
                    field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                    label=f'Default Password = {getattr(calvincTools().app_config, "NEWUSER_DEFAULT_PW", "N/A")}', 
                    position=(5, 0),
                    widget_type=QLabel,
                ),
            ])
        
        return flds

    def _build_fields(self):
        flds = super()._build_fields()
        
        from calvincTools import calvincTools
        from calvincTools.__version__ import __version__ as cTools_version
        
        versiontext_app = f"{getattr(calvincTools().app_config, 'APP_NAME', 'App')} Version: {getattr(calvincTools().app_config, 'APP_VERSION', 'N/A')}"
        versiontext_cTools = f"cTools Version: {cTools_version}"
        versiontext = f"{versiontext_app} |\N{black large circle}| {versiontext_cTools}"
        versioninfofld = self._formWidgets.get('versioninfo')
        if versioninfofld is not None:
            versioninfofld.widget.setText(versiontext)  # type: ignore
            
        # set text color of login failure message to red
        loginmsgfld = self._formWidgets.get('loginmsg')
        if loginmsgfld is not None:
            widg = loginmsgfld.widget
            widg.setStyleSheet("color: red;")  # type: ignore
        
        # set show password toggle to unchecked by default
        showpwfld = self._formWidgets.get('showPW')
        if showpwfld is not None:
            widg = showpwfld.widget
            widg.setCheckable(True)  # type: ignore
            widg.setChecked(False)  # type: ignore
            # show the icon, not the text
            widg.setText('')    # type: ignore  # hide the text, only show the icon   
            
        # set password field to Password mode
        pwfld = self._formWidgets.get('password')
        if pwfld is not None:
            widg = pwfld.widget
            widg.setPlaceholderText('Enter your password')  # type: ignore
        # use the show password toggle to determine the echo mode of the password field
        self._on_show_pw_toggled()  # type: ignore
        
        # set appnews background transparent and remove border to make it look more like a label than an edit box
        appnewsfld = self._formWidgets.get('appnews')
        if appnewsfld is not None:
            widg = appnewsfld.widget
            widg.setStyleSheet("background: transparent; border: none;")  # type: ignore
        
        self.show_app_news()
        
        return flds
        
    def defineActionButtons(self):
        return []

    def showNewRecordFlag(self) -> None:
        # no, let's not
        return 
    
    def initialdisplay(self):
        """
        Initializes a new record (truly a dummy record - it will not be saved) and displays it in the form. Also performs any necessary setup for the initial display of the form.
        """
        self.initializeRec()
    # initialdisplay()

    def fillFormFromcurrRec(self):
        # nope, let's not show any user info on the login form, that would be weird. Just show the blank form ready for input.
        return

    def show_app_news(self):
        # TODO: show appnews in the appnews field, which is really just a read-only text box that can be used to show news, tips, or whatever else might be useful to show on the login page
        from calvincTools import calvincTools
        
        newsfile = getattr(calvincTools().app_config, 'APP_NEWS_FILE', None)
        if newsfile is None:
            self._formWidgets.get('appnews').set_value("No news available.")  # type: ignore
            return
        try:
            with open(newsfile, 'r') as f:
                appnews = f.read()
            self._formWidgets.get('appnews').widget.setMarkdown(appnews)  # type: ignore
        except FileNotFoundError:
            self._formWidgets.get('appnews').set_value("No news available.")  # type: ignore
        return 

    # def _on_show_pw_toggled(self, checked: bool):
    def _on_show_pw_toggled(self):
        """Handle show password toggle."""
        import qtawesome        
        _iconlib = qtawesome.icon

        checked: bool = False
        showPWfld = self._formWidgets.get('showPW')
        if showPWfld is not None:
            spwWidg = showPWfld.widget
            checked = spwWidg.isChecked()  # type: ignore
        self._set_pwfld_EchoMode(QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password)  # type: ignore
        eyestate = "ph.eye-slash" if checked else "ph.eye-light"
        spwWidg.setIcon(_iconlib(eyestate))  # type: ignore     # later, do existence check
        
    
    def _set_pwfld_EchoMode(self, echo_mode: QLineEdit.EchoMode):
        """Set the echo mode of the password field."""
        pwfld = self._formWidgets.get('password')
        if pwfld is not None:
            pwwidg = pwfld.widget
            pwwidg.setEchoMode(echo_mode)  # type: ignore
    
    def _on_login_clicked(self):
        """Handle login button click event."""
        """Perform login logic. Return True if successful, False otherwise."""
        from . import current_user, set_current_user

        uname = self._formWidgets.get('username').get_value()   # type: ignore
        usrRec = self.userRecord(uname)
        self.setcurrRec(usrRec)
        if usrRec is None:
            self.try_again()
            return
        pw = self._formWidgets.get('password').get_value()     # type: ignore
        if self.verify_user(pw):
            self._formWidgets.get('greeting').set_value(f"Welcome, {usrRec.first_name}!")  # type: ignore
            self._formWidgets.get('loginmsg').set_value("")  # type: ignore
            set_current_user(usrRec)
            # log the login time
            usrRec.update_last_login()
            # emit signal or call callback to indicate successful login, if needed
            self.login_successful.emit()
            return
        self.try_again()
    # on_login_clicked
    
    def _on_dev_login_clicked(self):
        """Handle developer login toggle."""
        import app_secrets
        dev_usr = getattr(app_secrets, 'DEV_USR', '')
        dev_psw = getattr(app_secrets, 'DEV_PSW', '')

        self._formWidgets.get('username').set_value(dev_usr)  # type: ignore
        self._formWidgets.get('password').set_value(dev_psw)  # type: ignore
        
        self._formWidgets.get('login').widget.click()  # type: ignore
    # _on_dev_login_toggled
    
    def try_again(self):
        generic_fail_msg = "Login failed. Please check your username and password and try again."
        self._numtries += 1
        if self._numtries >= self._retries:
            self._formWidgets.get('loginmsg').set_value("Maximum login attempts exceeded. Please try again later.")  # type: ignore
            # disable login button
            login_btn = self._formWidgets.get('login').widget  # type: ignore
            login_btn.setEnabled(False)  # type: ignore
            
            # better yet, close the form and require reopening to try again, which will reset the retry count and re-enable the button
            self.close()
        else:
            self._formWidgets.get('loginmsg').set_value(generic_fail_msg)  # type: ignore
        # endif retries
    # try_again
    
    def reset_fields(self):
        # This one-liner clears the text and moves focus back to the username
        interactive_fields = ['username', 'password', 'greeting', 'loginmsg']
        [field.set_value('') for field in [self._formWidgets[FFF] for FFF in interactive_fields]]    # type: ignore
        self._formWidgets['username'].widget.setFocus()

    def userRecord(self, username):
        # type: (Text) -> Any
        modl = self.ORMmodel()
        ssnmkr = self.ssnmaker()
        assert modl is not None and ssnmkr is not None, "ORM model and sessionmaker must be defined"
        
        userwhere = self.ORMmodel().username == username    # type: ignore
        userRecs = Repository(ssnmkr, modl).get_all(userwhere)
        if userRecs is not None and len(userRecs) > 0:
            return userRecs[0]
        return None

    def verify_user(self, password):
        """
        verify that the password presented for the user is actually the passwoprd stored
        returns True if the password is correct or if password_optional=True for the user,
            False if not or if the user doesn't exist

        Args:
            username (_type_): _description_
            password (_type_): _description_

        Returns:
            _type_: _description_
        """
        # Placeholder for actual authentication logic
        # For example, you could query the database for the user and check the password hash
        # usrRec = self.userRecord(username)
        usrRec = self.currRec()
        if usrRec is not None:
            if not usrRec.is_active:
                return False
            if usrRec.password_optional:
                return True
            return verify_password(usrRec.password_hash,  password)
        return False
# LoginForm
    def end_of_class(self):
        """ place this after the all methods and comments in the class, to avoid accidentally leaving out a method or comment when copying/pasting or refactoring code"""
        pass