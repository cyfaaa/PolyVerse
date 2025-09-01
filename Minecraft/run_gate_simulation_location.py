
from mcpi_e.minecraft import Minecraft, BlockEvent
import mcpi_e.block as block
import requests, threading, time, json
import dictdiffer                                          
import copy
'''
config = open('config.json')
cfg = json.load(config)
rpcUrl = cfg['rpcUrl']
web3 = Web3(Web3.HTTPProvider(rpcUrl))
web3.middleware_onion.inject(geth_poa_middleware, layer=0)
'''
#python3 app2.py -m -i edge:// -c 106 -s 4 -v
#python3 /home/edge/Documents/pytorch-reid/CFSO/app2.py -m -i edge:// -c 106 -s 4 -v
MC_SERVER="192.168.1.104" # change to your minecraft server
STREAM_SERVER="http://192.168.1.123:5001/location"
MC_INI_POS=(-48,-10,274)
RL_SECUIRTY_POS=(350,185)


MC_SECUIRTY_POS=(-51,-3,274)

MC_RU_POS=(-45,-3,274)
MC_LU_POS=(-44,-3,263)
MC_RB_POS=(-67,-3,274)
MC_LB_POS=(-65,-3,265)


RL_RU_POS=(505,172)
RL_LU_POS=(100,172)
RL_RB_POS=(505,383)
RL_LB_POS=(100,383)


#mc = Minecraft.create(address,4711,"cyf")

class MCPlayer:
    def __init__(self, id, target,y,x):
        self.id = id
        self.target = target
        self.y=y
        self.x=x
    def release(self):
        print("Release player %d with target: %s" % (self.id,self.target))
        self.target = None
        self.y=None
        self.x=None


def creatPlaylist(mc):
    idlist=mc.getPlayerEntityIds()
    print(idlist)
    print("Available player list:",idlist)
    print("Current ID list size: %d"%len(idlist))
    return idlist

def resetPos(mc,id):
    mc.entity.setPos(id,MC_INI_POS)
    return 0

def resetAllPos(mc,idlist):
    for i in range(len(idlist)):
        mc.entity.setPos(idlist[i],MC_INI_POS)
    mc.postToChat("Reset all the players position")
    print("Reset all the players position")
    return 0

def getStreamData(url):
    r = requests.get(url)
    return r.json()

def simulateMove(mc,player):
    id=player.id
    x=player.x
    y=player.y
#MC_RU_POS=(-45,-3,274)
#MC_LU_POS=(-44,-3,263)
#MC_RB_POS=(-67,-3,274)
#MC_LB_POS=(-65,-3,265)


#RL_RU_POS=(505,172)
#RL_LU_POS=(100,172)
#RL_RB_POS=(505,383)
#RL_LB_POS=(100,383)

    newx= x * (11 / 400) +260+6
    newy= y * (-22 / 200) -27-5
     
    mc.entity.setPos(id,newy,-3,newx)
    return 0

def printMCPlayerList(MCPlayerList):
    n=0
    for player in MCPlayerList:
        print(player.id,player.target,player.y,player.x)
    for player in MCPlayerList:
        if player.target!=None:
            n+=1
    print("Simulating %d pedestrians"%n)
    return n

def posDiff(a_dict, b_dict, option): #TODO:change option
	diff = dictdiffer.diff(a_dict, b_dict)
	res={}
	for d in diff:
		if option == 'add' and d[0] == 'add':
			for i in range(len(d[2])):
				res[d[2][i][0]]=d[2][i][1]
		elif option == 'remove' and d[0] == 'remove':
			res[d[2][0][0]]=d[2][0][1]
	return res

def creatPlayDict(playerlist):
    playdict={}
    for player in playerlist:
        playdict[player.target]=[player.x,player.y]
    print("playerdict:",playdict)
    return playdict



def main():
    mc=Minecraft.create(MC_SERVER,4711)
    adminid=mc.getPlayerEntityId("cyf")
    idlist=creatPlaylist(mc)
    idlist.remove(adminid)
    resetAllPos(mc,idlist)
    playerlist=[]
    for i in range(len(idlist)):
        playerlist.append(MCPlayer(idlist[i],None,None,None))
    
    while True:
        rawstreamdata=getStreamData(STREAM_SERVER)
        streamdata={k:v for k,v in rawstreamdata.items()}

        print("Filtered stream data:",streamdata)
        for person in streamdata.keys(): #  assign player when user normally enter and exit the library
            y=streamdata[person][1]
            x=streamdata[person][0]
            # if the person is on the path, assign a player and simulate move
            for player in playerlist: 
                if player.target==person:
                    player.y=y
                    player.x=x # if the person is already assigned, update pos, break
                    break
                if player.target==None: # if the person is not assigned, assign and break
                    player.target=person
                    player.y=y
                    player.x=x
                    break
            if y>430 or y <120: # if the person is not on the path, release the player
                for player in playerlist:   
                    if player.target==person:
                        player.release()
                        resetPos(mc,player.id)
                        break
        
        playdict=creatPlayDict(playerlist)
        exitperson=posDiff(streamdata,playdict,'add')
        print("exitperson:",exitperson) #TODO: separatly update different states player and performance engineering
        for person in exitperson.keys(): # if the person suddenly dispear due to the camera lost, the corresponding player will be released 
            for player in playerlist:       #TODO: person will be blocked when there are too many people, and lost the tracking.
                if player.target==person:   
                    player.release()
                    resetPos(mc,player.id)
                    break

        n=printMCPlayerList(playerlist)
        mc.postToChat("simulating %d pedestrians"%n)
        
        for player in playerlist:
            if player.target!=None: #TODO: multi-thread by mingjin
                simulateMove(mc,player)
        #time.sleep(0.1)

if __name__ == "__main__":
    main()