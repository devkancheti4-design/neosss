#define main online_selfcheck
#include "/Users/kanchetidevieswar/neosss/dotlaw/originals/online.c"
#undef main
int main(void){ for(int x=0;x<256;x++) printf("%d%c", online_act(x), x%32==31?'\n':' '); return 0; }
