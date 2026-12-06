/****************************************************************
* UTIL.C							*

Release 5: RBBS 4.1 Edit 00 - Names now one large field
			    - Activated lstmsg for 1st 7 non-PERSONALs
			    - Inserted PERSONLY in main
Release 4: RBBS 4.0 Edit 21 - added confirmation request in creating
			      a new USERS.CCC file
			    - added settable bias value in creating
			      a newer CALLERS.CCC file
			    - repaired superuser
Release 1: RBBS 4.0 Edit 18

* Function included in this file is:

* main		calls chk_user, subject, select_subj, and performs
		the main command loop

****************************************************************/

#include	<bdscio.h>
#include	"rbbs4.h"

main()
{
	char	c[2];
	int	i;
	int	fd, ufd;
	struct	_sum	s;
	struct	_user	u;

#if	DATETIME
	get_date();
	strcpy(logdate,sysdate);
#endif
	keymenus=TRUE;
	upstr("dummy");
	setptr(m,lp);
    ready43();
	chk_user();
#if	!PERSONLY
	subject();
	select_subj(1,s);
#else
	strcpy(cmsgfile,"PERSONAL");
	sprintf(msgfile,"%s%s%s",DRIVE,capstr(cmsgfile),".MSG");
#endif
	msgct = load_cntrl(0,s);
	msg_info(msgct,TRUE);
	while(TRUE)
	{
        crlf(1);
        sprintf(tmpstr,"RBBS 4.3.0 - SYSOP                            Forum: %s",cmsgfile);
        outstr(tmpstr,1);
outstr("---------------------------------------------------------",1);
outstr("",1);
outstr("MESSAGES                       FORUMS",1);
outstr("  1 Compact                      4 Select",1);
outstr("  2 Read                         5 Add",1);
outstr("  8 Import text",1);
outstr("",1);
outstr("USERS",1);
outstr("  6 Add / edit",1);
outstr("  7 Compact",1);
outstr("  3 RESET DATABASE (deletes existing accounts)",1);
outstr("",1);
outstr("  9 Return to CP/M",1);
outstr("  Upgrade command: SYSUTLS:RBMIGR (board stopped)",1);
outstr("",1);
        outstr("Choice: ",4);
		menuin(c,"123456789");
		crlf(1);
		switch(*c-0x30)
		{
			case 1:
				rite_active(msgct,s);
				outstr("Loading new control",2);
				msgct = load_cntrl(msgct,s);
				msg_info(msgct,TRUE);
				for ( i = 1; i <= msgct; i++)
					prnt_ndx(i);
				break;

			case 2:
				crlf(1);
				read_msgs(msgct,s);
				break;	

			case 3:
				if (getyn("Are you sure"))
					nu_user();
				break;

#if	!PERSONLY
			case 4:
				select_subj(0,s);
				msgct = load_cntrl(0,s);
				msg_info(msgct,FALSE);
				break;

			case 5:
				add_subj();
				break;
#endif

			case 6:
				superuser();
				break;

			case 7:
				rite_user(u);
				break;

			case 8:
				if ( (ufd = open(DSK(USERS.CCC),2)) == ERROR)
					ioerr("Cannot open USERS.CCC");
				logon(ufd,u);
#if	!PERSONLY
				select_subj(FALSE,s);
#endif
				close(ufd);
				if(!prnt_instr())
					break;
				ntrlong(ufd,u,s);
				break;

			case 9:
				outstr("Finished",2);
				exit();
				break;

			default:
				outstr("Choice Error",2);
				break;
		}
	}
}
/****************************************************************/
