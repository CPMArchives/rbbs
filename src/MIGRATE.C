/* RBBS 4.3 explicit maintenance conversion. Never linked into the board.
 * RBMIGR converts; RBMIGR RECOVER rolls back an interrupted conversion.
 */
#include <bdscio.h>
#include "rbbs4.h"

end43(fd)
int fd;
{
    if (fd!=ERROR && close(fd)==ERROR) bad42("Migration close failed");
}

row43(fd,n,rec)
int fd,n;
char *rec;
{
    int count;
    if (seek(fd,n,0)==ERROR) bad42("Migration seek failed");
    count=read(fd,rec,1);
    if (count==ERROR) bad42("Migration read failed");
    return count;
}

put43(fd,n,rec,blocks)
int fd,n,blocks;
char *rec;
{
    int i,j;
    char check[SECSIZ];
    put42(fd,n,rec,blocks);
    for (i=0; i<blocks; ++i) {
        if (row43(fd,n+i,check)!=1) bad42("Migration verification read failed");
        for (j=0; j<SECSIZ; ++j)
            if (check[j]!=rec[i*SECSIZ+j]) bad42("Migration readback mismatch");
    }
}

make43(name)
char *name;
{
    int fd;
    if ((fd=creat(name))==ERROR) bad42("Cannot create migration staging file");
    return fd;
}

pkind(fd)
int fd;
{
    char rec[SECSIZ];
    if (row43(fd,0,rec)!=1) bad42("Missing source reading-position header");
    if (!rec[12] && !strcmp(rec,"RBBS42 READ1")) return 1;
    ckpos(fd); return 2;
}

oldrow(fd,n,u,kind)
int fd,n,kind;
struct _user *u;
{
    int i,v;
    char rec[SECSIZ],field[7];
    if (!row43(fd,n,rec)) return FALSE;
    posname(rec); strcpy(u->nm,rec);
    setmem(u->lstmsg,PUBLIC_AREAS*2,0);
    if (kind==2) unpackpos(u,rec);
    else for (i=0; i<16; ++i) {
        movmem(rec+32+6*i,field,6); field[6]=0;
        if ((v=posvalue(field))<0) bad42("Invalid legacy reading position");
        u->lstmsg[i]=v;
    }
    return TRUE;
}

findnew(fd,name)
int fd;
char *name;
{
    int n;
    char rec[SECSIZ];
    for (n=1; n<32767; ++n) {
        if (!row43(fd,n,rec)) return 0;
        valpos(rec);
        if (!strcmp(rec,name)) return n;
    }
    bad42("Too many reading-position records");
}

getuser(fd,n,u)
int fd,n;
struct _user *u;
{
    int i,v;
    char rec[SECSIZ],name[32],field[5];
    if (row43(fd,n,rec)!=1) bad42("Truncated USERS.CCC");
    for (i=0; i<31 && rec[i]; ++i);
    if (i==31) bad42("Unterminated account name in USERS.CCC");
    setmem(name,32,0); movmem(rec,name,i); capstr(name); posname(name);
    strcpy(u->nm,name); setmem(u->lstmsg,PUBLIC_AREAS*2,0);
    for (i=0; i<7; ++i) {
        movmem(rec+LMG0+4*i,field,4); field[4]=0;
        if ((v=posvalue(field))<0 || v>999)
            bad42("Invalid USERS.CCC legacy reading position");
        u->lstmsg[i]=v;
    }
}

users43(fd)
int fd;
{
    int n;
    char rec[SECSIZ];
    if (row43(fd,0,rec)!=1) bad42("Cannot read USERS.CCC header");
    rec[127]=0; n=-1;
    sscanf(rec,"MAX REC: %d",&n);
    if (n<0 || n>32766) bad42("Invalid USERS.CCC record count");
    return n;
}

rename43(from,to)
char *from,*to;
{
    if (rename(from,to)==ERROR) bad42("Migration rename failed; use RBMIGR RECOVER.");
}

remove43(name)
char *name;
{
    if (exists43(name) && unlink(name)==ERROR) bad42("Cannot remove migration file");
}

recover()
{
    int fd,hadpos;
    char rec[SECSIZ];
    if ((fd=open(DSK(RBBS43.MIG),0))==ERROR) {
        outstr("No interrupted migration marker. No files changed.",2); return;
    }
    if (row43(fd,0,rec)!=1 || rec[11] || strcmp(rec,"RBBS43 MIG1")
        || (rec[16]!=0 && rec[16]!=1)) bad42("Invalid migration journal; restore full backup.");
    hadpos=rec[16]; end43(fd);
    if (!getyn("Restore pre-migration files and remove staged files")) return;
    if (exists43(DSK(SUBJECTS.BAK))) {
        remove43(DSK(SUBJECTS.CCC));
        rename43(DSK(SUBJECTS.BAK),DSK(SUBJECTS.CCC));
    } else if (!exists43(DSK(SUBJECTS.CCC))) bad42("Missing forum directory and backup");
    if (hadpos) {
        if (exists43(DSK(READPOS.BAK))) {
            remove43(DSK(READPOS.CCC));
            rename43(DSK(READPOS.BAK),DSK(READPOS.CCC));
        } else if (!exists43(DSK(READPOS.CCC))) bad42("Missing reading positions and backup");
    } else remove43(DSK(READPOS.CCC));
    remove43(DSK(SUBJECTS.NEW)); remove43(DSK(READPOS.NEW));
    remove43(DSK(RBBS43.MIG));
    outstr("Recovery complete. Original files restored; run RBMIGR to convert.",2);
}

migrate()
{
    int fd,ufd,oldfd,outfd,sfd,n,kind,dirkind,users,i,j,total;
    char areas[AREA_BYTES],rec[SECSIZ];
    struct _user u,other;
    if (exists43(DSK(RBBS43.MIG)))
        bad42("Migration incomplete: run SYSUTLS:RBMIGR RECOVER.");
    if ((fd=open(DSK(SUBJECTS.CCC),0))==ERROR) bad42("Cannot open SUBJECTS.CCC");
    n=getareas(fd,areas,TRUE); end43(fd);
    dirkind=areas[5]=='3' ? 3 : 0;
    oldfd=open(DSK(READPOS.CCC),0); kind=0;
    if (oldfd!=ERROR) {
        kind=pkind(oldfd);
        for (i=1; i<32767 && oldrow(oldfd,i,u,kind); ++i);
        if (i==32767) bad42("Too many source reading-position records");
    }
    if ((ufd=open(DSK(USERS.CCC),0))==ERROR) bad42("Cannot open USERS.CCC");
    users=users43(ufd);
    for (i=1; i<=users; ++i) {
        getuser(ufd,i,u);
        for (j=1; j<i; ++j) {
            getuser(ufd,j,other);
            if (!strcmp(u.nm,other.nm)) bad42("Duplicate account name in USERS.CCC");
        }
    }
    if (dirkind==3 && kind==2) {
        for (i=1; i<=users; ++i) {
            getuser(ufd,i,u);
            if (!findnew(oldfd,u.nm)) bad42("Migrated account positions missing; restore backup.");
        }
        end43(oldfd); end43(ufd);
        outstr("Already RBBS 4.3 format. No files changed.",2); return;
    }
    if (dirkind==3 || kind==2) bad42("Mixed migration formats; restore a complete backup.");
    if (exists43(DSK(SUBJECTS.NEW)) || exists43(DSK(READPOS.NEW))
        || exists43(DSK(SUBJECTS.BAK)) || exists43(DSK(READPOS.BAK)))
        bad42("Staging or backup files already exist; archive them before retrying.");
    outstr("RBBS 4.3 migration: preserve accounts, messages and existing reading positions.",2);
    outstr("Stop the board; keep a complete disk backup. Original data files will be retained.",1);
    if (!getyn("Convert forum directory and reading positions")) {
        end43(oldfd); end43(ufd); outstr("Cancelled. No files changed.",1); return;
    }
    setmem(rec,SECSIZ,0); strcpy(rec,"RBBS43 MIG1"); rec[16]=(oldfd!=ERROR);
    fd=make43(DSK(RBBS43.MIG)); put43(fd,0,rec,1); end43(fd);
    sfd=make43(DSK(SUBJECTS.NEW));
    sprintf(areas,"%02d",n); movmem("V43",areas+3,4); areas[7]=' ';
    put43(sfd,0,areas,AREA_RECORDS);
    getareas(sfd,areas,FALSE); end43(sfd);
    outfd=make43(DSK(READPOS.NEW)); poshead(rec); put43(outfd,0,rec,1);
    total=0;
    if (oldfd!=ERROR) {
        for (i=1; i<32767 && oldrow(oldfd,i,u,kind); ++i) {
            if (findnew(outfd,u.nm)) bad42("Duplicate legacy reading-position account name");
            packpos(u,rec); put43(outfd,++total,rec,1);
        }
    }
    for (i=1; i<=users; ++i) {
        getuser(ufd,i,u);
        if (!findnew(outfd,u.nm)) {
            if (total==32766) bad42("Too many migrated reading-position records");
            packpos(u,rec); put43(outfd,++total,rec,1);
        }
    }
    ckpos(outfd);
    for (i=1; i<=total; ++i) {
        if (row43(outfd,i,rec)!=1) bad42("Truncated staged positions");
        valpos(rec);
    }
    end43(oldfd); end43(ufd); end43(outfd);
    rename43(DSK(SUBJECTS.CCC),DSK(SUBJECTS.BAK));
    if (kind) rename43(DSK(READPOS.CCC),DSK(READPOS.BAK));
    rename43(DSK(SUBJECTS.NEW),DSK(SUBJECTS.CCC));
    rename43(DSK(READPOS.NEW),DSK(READPOS.CCC));
    remove43(DSK(RBBS43.MIG));
    outstr("Migration complete. Original files retained as .BAK; accounts/messages unchanged.",2);
}

main()
{
    int length;
    char args[SECSIZ];
    keymenus=TRUE; expert=FALSE; belflg=FALSE; setmem(sav,SECSIZ,0);
    length=peek(0x80)&127;
    movmem(0x81,args,length); args[length]=0; capstr(args);
    outstr("RBBS 4.3.0 - explicit maintenance migration",1);
    if (!strcmp(args,"RECOVER")) recover();
    else if (!*args) migrate();
    else outstr("Usage: RBMIGR or RBMIGR RECOVER",2);
    rexit();
}
