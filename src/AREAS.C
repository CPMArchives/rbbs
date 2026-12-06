/* RBBS 4.3: bounded, versioned forum directory and single-key selection. */
#include <bdscio.h>
#include "rbbs4.h"

bad42(message)
char *message;
{
    outstr(message,2);
    outstr("RBBS stopped; restore or repair the file before retrying.",1);
    rexit();
}

put42(fd,number,rec,blocks)
int fd,number,blocks;
char *rec;
{
    if (seek(fd,number,0)==ERROR || write(fd,rec,blocks)!=blocks)
        bad42("RBBS data write failed");
}

areaname(name)
char *name;
{
    int i,c;
    if (!*name || strlen(name)>8) return FALSE;
    for (i=0; c=name[i]; ++i)
        if (!(c>='A' && c<='Z') && !(c>='0' && c<='9')
            && c!='_' && c!='-') return FALSE;
    return TRUE;
}

getareas(fd,rec,legacy)
int fd,legacy;
char *rec;
{
    int n,i,j;
    char name[9],other[9];
    setmem(rec,AREA_BYTES,' ');
    if (fd==ERROR || seek(fd,0,0)==ERROR || read(fd,rec,1)!=1)
        bad42("Cannot read SUBJECTS.CCC");
    if (rec[0]<'0' || rec[0]>'9' || rec[1]<'0' || rec[1]>'9'
        || rec[2]!=0) bad42("Invalid forum directory count");
    n=(rec[0]-'0')*10+rec[1]-'0';
    if (n<2 || n>TOTAL_AREAS) bad42("Forum directory count out of range");
    if (rec[3]=='V' && rec[4]=='4' && rec[5]=='3' && !rec[6]) {
        if (read(fd,rec+SECSIZ,2)!=2) bad42("Truncated V43 forum directory");
    } else if (rec[3]=='V' && rec[4]=='4' && rec[5]=='2' && !rec[6]) {
        if (!legacy) bad42("Migration required: run SYSUTLS:RBMIGR.");
        if (n>17) bad42("V42 forum count out of range");
        if (read(fd,rec+SECSIZ,1)!=1) bad42("Truncated V42 forum directory");
    } else {
        if (!legacy) bad42("Migration required: run SYSUTLS:RBMIGR.");
        if (n>8) bad42("Unsupported legacy forum directory");
        for (i=3; i<8; ++i)
            if (rec[i]!=' ') bad42("Unknown forum directory version");
    }
    for (i=1; i<=n; ++i) {
        movmem(rec+8*i,name,8); name[8]=0; capstr(name);
        if (!areaname(name)) bad42("Invalid forum filename");
        if (i==1 && strcmp(name,"PERSONAL")) bad42("Area 1 must be PERSONAL");
        for (j=1; j<i; ++j) {
            movmem(rec+8*j,other,8); other[8]=0; capstr(other);
            if (!strcmp(name,other)) bad42("Duplicate forum filename");
        }
    }
    return n;
}

wrareas(fd,n,rec)
int fd,n;
char *rec;
{
    if (n<2 || n>TOTAL_AREAS) bad42("Forum directory limit exceeded");
    sprintf(rec,"%02d",n);
    movmem("V43",rec+3,4);
    rec[7]=' ';
    put42(fd,0,rec,AREA_RECORDS);
}

pickarea(fd,n,rec)
int fd,n;
char *rec;
{
    int choice;
    char input[2],key;
    do {
        if (!*sav) displ_subj(fd,n,rec);
        outstr("Forum number: ",4);
        menuin(input,AREA_KEYS);
        key=toupper(input[0]);
        choice=0;
        if (key>='1' && key<='9') choice=key-'0';
        if (key>='A' && key<='X') choice=key-'A'+10;
        crlf(1);
        if (choice<1 || choice>n) outstr("Forum choice out of range.",1);
    } while (choice<1 || choice>n);
    return choice;
}

rdareas(fd,rec)
int fd;
char *rec;
{
    return getareas(fd,rec,FALSE);
}

exists43(name)
char *name;
{
    int fd;
    if ((fd=open(name,0))==ERROR) return FALSE;
    close(fd); return TRUE;
}

ready43()
{
    int fd;
    char rec[AREA_BYTES];
    if (exists43(DSK(RBBS43.MIG)))
        bad42("Migration incomplete: run SYSUTLS:RBMIGR RECOVER.");
    fd=open(DSK(SUBJECTS.CCC),0);
    rdareas(fd,rec); close(fd);
    if ((fd=open(DSK(READPOS.CCC),0))==ERROR)
        bad42("Migration required: run SYSUTLS:RBMIGR.");
    ckpos(fd); close(fd);
}
