/* RBBS 4.3 READ2: name[32], 32 little-endian 15-bit values, reserved[32].
 * Conversion is only performed by the explicit RBMIGR maintenance command.
 */
#include <bdscio.h>
#include "rbbs4.h"

posvalue(s)
char *s;
{
    int i,n,d;
    n=0;
    for (i=0; i<6 && s[i]; ++i) {
        d=s[i]-'0';
        if (d<0 || d>9 || n>3276 || (n==3276 && d>7)) return -1;
        n=n*10+d;
    }
    if (!i || i>5) return -1;
    return n;
}

posname(rec)
char *rec;
{
    int i,c;
    if (!rec[0] || rec[0]==' ' || rec[30] || rec[31])
        bad42("Invalid reading-position account name");
    for (i=0; rec[i]; ++i) {
        c=rec[i]&255;
        if (c<32 || c==127 || (c<128 && toupper(c)!=c))
            bad42("Noncanonical reading-position account name");
    }
    if (rec[i-1]==' ') bad42("Noncanonical reading-position account name");
}

poshead(rec)
char *rec;
{
    setmem(rec,SECSIZ,0);
    strcpy(rec,POS_MAGIC);
    rec[16]=POS_CAPACITY; rec[17]=1;
}

ckpos(fd)
int fd;
{
    int i;
    char rec[SECSIZ];
    if (seek(fd,0,0)==ERROR || read(fd,rec,1)!=1)
        bad42("Cannot read READPOS.CCC header");
    if (rec[12] || strcmp(rec,POS_MAGIC))
        bad42("Migration required or unknown READPOS format: run SYSUTLS:RBMIGR.");
    if ((rec[16]&255)!=POS_CAPACITY || rec[17]!=1)
        bad42("Unsupported READPOS capacity or encoding");
    for (i=13; i<SECSIZ; ++i)
        if (i!=16 && i!=17 && rec[i]) bad42("Unknown READPOS header flags");
}

valpos(rec)
char *rec;
{
    int i;
    posname(rec);
    for (i=0; i<POS_CAPACITY; ++i)
        if (rec[33+2*i]&128) bad42("Reading position exceeds 32767");
    for (i=32+2*POS_CAPACITY; i<SECSIZ; ++i)
        if (rec[i]) bad42("Unknown reading-position extension data");
}

packpos(u,rec)
struct _user *u;
char *rec;
{
    int i,v;
    setmem(rec,SECSIZ,0); strcpy(rec,u->nm);
    for (i=0; i<PUBLIC_AREAS; ++i) {
        v=u->lstmsg[i];
        if (v<0) bad42("Negative reading position");
        rec[32+2*i]=v&255; rec[33+2*i]=(v>>8)&127;
    }
    valpos(rec);
}

unpackpos(u,rec)
struct _user *u;
char *rec;
{
    int i;
    valpos(rec);
    for (i=0; i<PUBLIC_AREAS; ++i)
        u->lstmsg[i]=(rec[32+2*i]&255)+((rec[33+2*i]&255)<<8);
}

initpos()
{
    int fd;
    char rec[SECSIZ];
    if ((fd=creat(DSK(READPOS.CCC)))==ERROR)
        bad42("Cannot initialize READPOS.CCC");
    poshead(rec); put42(fd,0,rec,1);
    setmem(rec,SECSIZ,0); strcpy(rec,"SYSOP"); put42(fd,1,rec,1);
    if (close(fd)==ERROR) bad42("Cannot close initialized reading positions");
}

readpos(u,save)
struct _user *u;
int save;
{
    int fd,number,count;
    char rec[SECSIZ];
    if ((fd=open(DSK(READPOS.CCC),2))==ERROR)
        bad42("Reading-position file missing: run SYSUTLS:RBMIGR.");
    ckpos(fd);
    for (number=1; number<32767; ++number) {
        count=read(fd,rec,1);
        if (count==ERROR) bad42("READPOS.CCC read failed");
        if (!count) break;
        valpos(rec);
        if (!strcmp(rec,u->nm)) break;
    }
    if (number==32767) bad42("READPOS.CCC is full");
    if (save) {
        packpos(u,rec); put42(fd,number,rec,1);
    } else {
        if (!count) bad42("Account reading positions missing; restore a complete backup.");
        unpackpos(u,rec);
    }
    if (close(fd)==ERROR) bad42("Cannot close READPOS.CCC");
}
