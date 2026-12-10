from typing import Any, List, Type
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QListWidget, QWidget, 
    QLineEdit, QCheckBox, QLabel, QPushButton,
    )
from sqlalchemy.orm import Session, sessionmaker

from calvincTools.utils.forms import (
    cSRFMultiRecordWrapper, cSRFRecordList, cSRFRecordList_Record,
    cQFormFieldDef, cQFormLayout,
    )
from calvincTools.utils import get_primary_key_column
from calvincTools.database import (get_cMenu_sessionmaker, Repository, )
from calvincTools.utils.forms.definitions.cQFormLayout import cQFormLayout

from .pwegg import hash_password
from .decorators import (active_user_required, superuser_required, )

class loaddfltNewPW:
    _dfltNewPW = None 
    
    def __init__(self) -> None:
        from calvincTools import calvincTools

        app_config = getattr(calvincTools(), 'app_config', None)
        _parmKey = "NEWUSER_DEFAULT_PW"

        self._dfltNewPW = getattr(app_config, _parmKey, "password123")
    # __init__
class loadUsermodel:
    def __init__(self):
        from .models import User
        self.User = User
class loadchgPWDlg:
    def __init__(self):
        from .chngPW_dlg import chngPW_dlg
        self.chngPW_dlg = chngPW_dlg

class userEditFmRecord(cSRFRecordList_Record):
    # _ORMmodel = User
    _ssnmaker = get_cMenu_sessionmaker()
    
    def __init__(self, record, parent=None):
        self._ORMmodel = loadUsermodel().User
        self._primary_key = get_primary_key_column(self._ORMmodel)
        super().__init__(record, parent)
    
    def defineFields(self) -> List[cQFormFieldDef] | None:
        flds = [
            cQFormFieldDef(name="id", label="|", label_alignment = Qt.AlignmentFlag.AlignRight, 
                widget_type=QLabel, readonly=True,
                position=(0, 0), minimum_width=50,),
            cQFormFieldDef(name="username", label="|", label_alignment = Qt.AlignmentFlag.AlignRight, 
                widget_type=QLineEdit,
                position=(0, 1), minimum_width=150,),
            cQFormFieldDef(name="first_name", label="|", label_alignment = Qt.AlignmentFlag.AlignRight, 
                widget_type=QLineEdit,
                position=(0, 2), minimum_width=150,),
            cQFormFieldDef(name="last_name", label="|", label_alignment = Qt.AlignmentFlag.AlignRight, 
                widget_type=QLineEdit,
                position=(0, 3), minimum_width=150,),
            cQFormFieldDef(name="email", label="|", label_alignment = Qt.AlignmentFlag.AlignRight, 
                widget_type=QLineEdit,
                position=(0, 4), minimum_width=175, ),
            cQFormFieldDef(name="password_optional", label="|", widget_type=QCheckBox,
                lblChkBxYesNo={True: "PW OPT", False: ""},
                position=(0, 5),),
            cQFormFieldDef(name="password_hash", label=" ", widget_type=QLabel, invisible=True,),  # hidden field to store PW hash, not editable
            cQFormFieldDef(name="password_btn", field_type=cQFormFieldDef.cQFormFieldType.INTERNAL,
                label="\nPW", widget_type=QPushButton,
                on_change = self.change_password,  # type: ignore
                position=(0, 6),),
            cQFormFieldDef(name="active_status", label="|", widget_type=QCheckBox,
                lblChkBxYesNo={True: "ACTV", False: "INACTV"},
                position=(0, 7),),
            cQFormFieldDef(name="is_superuser", label="|", widget_type=QCheckBox,
                lblChkBxYesNo={True: "SPUSR", False: ""},
                position=(0, 8),),
            cQFormFieldDef(name="permissions", label="|", label_alignment = Qt.AlignmentFlag.AlignRight, 
                widget_type=QLineEdit,
                position=(0, 9), minimum_width=200,),
            cQFormFieldDef(name="menuGroup", label="|", label_alignment = Qt.AlignmentFlag.AlignRight, 
                widget_type=QLineEdit,
                position=(0, 10), minimum_width=50,),
            cQFormFieldDef(name="date_joined", label="date joined:", widget_type=QLabel, readonly=True,
                position=(1, 0, 1, 2),),
            cQFormFieldDef(name="last_login", label="last login:", widget_type=QLabel, readonly=True,
                position=(1, 3, 1, 2),),
            ]
        return flds
    # defineFields

    def fillFormFromcurrRec(self):
        super().fillFormFromcurrRec()
        self.set_pwBtn_wording()  # update button text based on current record's password hash
        
    def set_pwBtn_wording(self):
        text = "Change\nPW" if self.currRec().password_hash else "Set\nPW"  # type: ignore
        self._formWidgets.get('password_btn').widget.setText(text)  # type: ignore
    # set_pwBtn_wording
        
    def change_password(self):
        # # for security, changing PW requires entering new PW in a dialog
        chngPW_dlg = loadchgPWDlg().chngPW_dlg
        dlg = chngPW_dlg()
        id = self.currRec().id  # type: ignore
        dlg.exec_chg_PW(id, require_oldPW=False)  # type: ignore
        
        self.fillFormFromcurrRec()  # refresh form to reflect new password status
    # change_password
    
# userEditFmRecord
    def end_of_class(self):
        """ place this after the all methods and comments in the class, to avoid accidentally leaving out a method or comment when copying/pasting or refactoring code"""
        pass    

class userEditFm(cSRFRecordList):
    _ssnmaker = get_cMenu_sessionmaker()
    _recordClass = userEditFmRecord
    
    def __init__(self, ORMmodel: Type[Any] | None = None, linkFld: Any = None, parent_linkFld: Any = None, session_factory: sessionmaker[Session] | None = None, viewClass: type[QListWidget] = QListWidget, recordClass: type[cSRFRecordList_Record] | None = None, parent: QWidget | None = None, *args, **kwargs):
        self._ORMmodel = loadUsermodel().User
        self._primary_key = get_primary_key_column(self._ORMmodel)
        super().__init__(ORMmodel, linkFld, parent_linkFld, session_factory, viewClass, recordClass, parent, *args, **kwargs)
        
    def defineFields(self) -> List[cQFormFieldDef] | None:
        return None # fields are defined in record class
        # ?? return []
        
    def _buildFormLayout(self) -> cQFormLayout:
        layouts = super()._buildFormLayout()
        
        def add_hdr_col(label, size, col):
            wdgt = QLabel(label)
            wdgt.setMinimumWidth(size)
            layouts.fixed_top.addWidget(wdgt, 0, col)

        # add header row
        add_hdr_col("ID", 50, 0)
        add_hdr_col("Username", 150, 1)
        add_hdr_col("First Name", 150, 2)
        add_hdr_col("Last Name", 150, 3)
        add_hdr_col("Email", 175, 4)
        add_hdr_col("Password", 30, 5)
        # add_hdr_col(" ", 10, 6)  # for change PW button
        add_hdr_col("Status", 80, 7)
        add_hdr_col("Superuser", 80, 8)
        add_hdr_col("Permissions", 60, 9)
        add_hdr_col("Menu Group", 20, 10)
        
        return layouts
    
    def new_record(self):
        # override new_record to set default values for new user records
        User = loadUsermodel().User
        rec = User(
            username="newuser",
            first_name="New",
            last_name="User",
            email="",
            password_optional=False,
            password_hash='',
            active_status=True,
            is_superuser=False,
            permissions="",
            date_joined=datetime.now(),
        )
        _dfltNewPW = loaddfltNewPW()._dfltNewPW  # load default PW from database
        rec.set_password(_dfltNewPW)  # set default password for new users
        return rec
# userEditFm
    def end_of_class(self):
        """ place this after the all methods and comments in the class, to avoid accidentally leaving out a method or comment when copying/pasting or refactoring code"""
        pass

@superuser_required
# mebbe later create a permission specifically for user management and require that instead of superuser status, but for now I'll just require superuser status since that's easier and will work for testing - I can always change it to a specific permission later when I have that available if I decide that's more appropriate
class editUsersForm(cSRFMultiRecordWrapper):
    _formname = "Edit Users"
    
    def defineFields(self) -> List[cQFormFieldDef] | None:
        flds = [
            cQFormFieldDef(name="userList", field_type=cQFormFieldDef.cQFormFieldType.SUBFORM,
                widget_type=userEditFm,
                position=(0, 0),),
            ]

        return flds

    def _buildFormLayout(self) -> cQFormLayout:
        layouts = super()._buildFormLayout()
        
        # set form width
        self.setMinimumWidth(1500)
        
        # add hints in header
        _dfltNewPW = loaddfltNewPW()._dfltNewPW  # load default PW from database
        PWhint = QLabel(f"default PW is '{_dfltNewPW}' for new users - change after creating user")
        layouts.fixed_top.addWidget(PWhint, 0, 0)
        
        return layouts
# editUsersForm
    def end_of_class(self):
        """ place this after the all methods and comments in the class, to avoid accidentally leaving out a method or comment when copying/pasting or refactoring code"""
        pass

