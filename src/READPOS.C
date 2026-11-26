/* RBBS 4.2: one 128-byte record per account NAME, never per USERS slot.
 * Header: NUL-terminated RBBS42 READ1. Data: name[32], 16 x six-byte
 * decimal values including NUL. Legacy seven counters migrate on first save.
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

readpos(u,save)
struct _user *u;
int save;
{
    int fd,number,count,i,value;
    char rec[SECSIZ];
    if ((fd=open(DSK(READPOS.CCC),2))==ERROR) {
        if (!save) return;
        if ((fd=creat(DSK(READPOS.CCC)))==ERROR)
            bad42("Cannot create READPOS.CCC");
        setmem(rec,SECSIZ,0);
        strcpy(rec,"RBBS42 READ1");
        put42(fd,0,rec,1);
    }
    if (seek(fd,0,0)==ERROR || read(fd,rec,1)!=1)
        bad42("Cannot read READPOS.CCC header");
    if ((rec[12] || strcmp(rec,"RBBS42 READ1"))) bad42("Unknown READPOS.CCC version");
    for (number=1; number<32767; ++number) {
        count=read(fd,rec,1);
        if (count==ERROR) bad42("READPOS.CCC read failed");
        if (!count) break;
        if (rec[NAMELGTH] || rec[31]) bad42("Invalid READPOS.CCC account name");
        if (!strcmp(rec,u->nm)) break;
    }
    if (number==32767) bad42("READPOS.CCC is full");
    if (save) {
        setmem(rec,SECSIZ,0);
        strcpy(rec,u->nm);
        for (i=0; i<PUBLIC_AREAS; ++i) {
            if (u->lstmsg[i]<0) bad42("Negative reading position");
            sprintf(rec+32+6*i,"%d",u->lstmsg[i]);
        }
        put42(fd,number,rec,1);
    } else if (count) {
        for (i=0; i<PUBLIC_AREAS; ++i) {
            value=posvalue(rec+32+6*i);
            if (value<0) bad42("Invalid READPOS.CCC reading position");
            u->lstmsg[i]=value;
        }
    }
    if (close(fd)==ERROR) bad42("Cannot close READPOS.CCC");
}
